"""

  triagem      clona cada repositorio e conta commits com prefixo "refactor:"
  commits      lista os commits "refactor:" (hash, data, autor, mensagem, #PR/#issue citados)
  github       (precisa de GITHUB_TOKEN; use --so-candidatos) metadados dos repositorios, PRs e issues citados,
               com marcacao de quais foram abertas ate 60 dias antes do commit
  diffs        salva o git diff de cada commit e sinaliza padroes GoF CANDIDATOS (heuristica)
  permanencia  para cada arquivo alterado, acha a proxima alteracao posterior (insumo da RQ2)
  anotacao     gera a planilha para identificacao manual do padrao, evento (RQ1) e motivo (RQ3)
  resumo       devolve a planilha original com as colunas "Padrao GoF candidato" e "Observacao" preenchidas

Uso:
  python coletar_dados.py --csv Pasta_Planilha1_.csv --out dados triagem
  python coletar_dados.py --csv Pasta_Planilha1_.csv --out dados --repos pytest-dev/pytest commits
"""
import argparse
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime
from pathlib import Path

US, RS = "\x1f", "\x1e"          
PR_IN_SUBJECT = re.compile(r"\(#(\d+)\)\s*$")
ANY_REF = re.compile(r"(?<![\w/])#(\d{1,7})\b")
MAX_REFS = 10                      # maximo de #N analisados por commit

# --- Heuristica de padroes GoF CANDIDATOS (apenas para priorizar leitura manual) ---
GOF_CLASS_SUFFIX = {
    "Factory": "Factory", "Builder": "Builder", "Prototype": "Prototype",
    "Singleton": "Singleton", "Adapter": "Adapter", "Bridge": "Bridge",
    "Composite": "Composite", "Decorator": "Decorator", "Facade": "Facade",
    "Proxy": "Proxy", "Command": "Command", "Interpreter": "Interpreter",
    "Iterator": "Iterator", "Mediator": "Mediator", "Memento": "Memento",
    "Observer": "Observer", "State": "State", "Strategy": "Strategy",
    "Visitor": "Visitor",
}
RE_CLASS = re.compile(r"^\+\s*class\s+\w*?(" + "|".join(GOF_CLASS_SUFFIX) + r")\w*\b")
RE_MSG = re.compile(
    r"\b(singleton|abstract factory|factory|builder|prototype|adapter|bridge|composite|"
    r"decorator|facade|flyweight|proxy|chain of responsibility|command pattern|interpreter|"
    r"iterator|mediator|memento|observer|state pattern|strategy|template method|visitor|"
    r"design pattern)\b", re.I)


# ----------------------------------------------------------------- utilidades
def read_repos(csv_path):
    raw = Path(csv_path).read_bytes()
    for enc in ("utf-8-sig", "cp1252"):
        try:
            text, used = raw.decode(enc), enc
            break
        except UnicodeDecodeError:
            continue
    rows = list(csv.reader(text.splitlines(), delimiter=";"))
    header, body = rows[0], [r for r in rows[1:] if r and r[0].strip()]
    return header, body, used


def slug_dir(slug):
    return slug.replace("/", "__")


def run_git(gitdir, *args):
    p = subprocess.run(["git", "--git-dir", str(gitdir), *args], capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError((p.stderr or "").strip() or f"git {args[0]} falhou")
    return p.stdout


def write_csv(path, header, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(header)
        w.writerows(rows)
    print(f"  -> {path} ({len(rows)} linhas)")


def read_csv_dicts(path):
    if not path.exists():
        sys.exit(f"Arquivo {path} nao encontrado. Rode a etapa anterior primeiro.")
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=";"))


def parse_date(s):
    return datetime.fromisoformat(s)


# ----------------------------------------------------------------- clonagem/log
def ensure_clone(out, slug, url, full):
    gitdir = out / "repos" / (slug_dir(slug) + ".git")
    if gitdir.exists():
        return gitdir
    gitdir.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["git", "clone", "--bare", "--quiet"]
    if not full:
        cmd.append("--filter=blob:none")   # so commits/arvores; blobs sob demanda
    cmd += [url, str(gitdir)]
    print(f"  clonando {slug} ...", flush=True)
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip())
    return gitdir


def is_refactor(subject, ignore_case):
    pat = r"^refactor(\([^)]*\))?!?:"
    return re.match(pat, subject, re.I if ignore_case else 0) is not None


def git_log(gitdir, since=None, until=None, with_body=False):
    fmt = f"%H{US}%aI{US}%an{US}%s" + (f"{US}%b" if with_body else "") + RS
    args = ["log", "--no-merges", f"--format={fmt}"]
    if since:
        args.append(f"--since={since}")
    if until:
        args.append(f"--until={until}")
    recs = []
    for rec in run_git(gitdir, *args).split(RS):
        rec = rec.strip("\n")
        if rec:
            parts = rec.split(US)
            parts += [""] * (5 - len(parts))
            recs.append(parts)
    return recs


def selected_repos(args, rows):
    sel = [(r[0].strip(), r[1].strip()) for r in rows]
    if args.repos:
        want = {s.lower() for s in args.repos}
        sel = [x for x in sel if x[0].lower() in want]
    return sel


# ----------------------------------------------------------------- etapas
def etapa_triagem(args, out, repos):
    rows = []
    for slug, url in repos:
        try:
            g = ensure_clone(out, slug, url, args.full_clone)
            log = git_log(g, args.since, args.until)
            ref = [r for r in log if is_refactor(r[3], args.ignore_case)]
            dates = sorted(r[1] for r in ref)
            pct = f"{100 * len(ref) / len(log):.2f}" if log else "0"
            rows.append([slug, len(log), len(ref), pct,
                         dates[0][:10] if dates else "", dates[-1][:10] if dates else "", ""])
            print(f"  {slug}: {len(ref)} commits refactor: de {len(log)}")
        except Exception as e:
            rows.append([slug, "", "", "", "", "", f"ERRO: {e}"[:200]])
            print(f"  {slug}: ERRO {e}")
    write_csv(out / "triagem.csv", ["repositorio", "commits_sem_merge", "commits_refactor",
              "pct_refactor", "primeiro_refactor", "ultimo_refactor", "erro"], rows)


def etapa_commits(args, out, repos):
    rows = []
    for slug, url in repos:
        try:
            g = ensure_clone(out, slug, url, args.full_clone)
            log = git_log(g, args.since, args.until, with_body=True)
        except Exception as e:
            print(f"  {slug}: ERRO {e}")
            continue
        ref = [r for r in log if is_refactor(r[3], args.ignore_case)]
        if args.max_por_repo:
            ref = ref[:args.max_por_repo]            # mais recentes primeiro
        for h, date, author, subj, body in ref:
            m = PR_IN_SUBJECT.search(subj)
            refs = []
            for n in ([m.group(1)] if m else []) + ANY_REF.findall(subj + "\n" + body):
                if n not in refs:
                    refs.append(n)
            rows.append([slug, h, date, author, subj, body.strip()[:2000],
                         m.group(1) if m else "", ",".join(refs[:MAX_REFS]),
                         f"https://github.com/{slug}/commit/{h}"])
        print(f"  {slug}: {len(ref)} commits coletados")
    write_csv(out / "commits_refactor.csv", ["repositorio", "hash", "data", "autor", "assunto",
              "corpo", "pr_no_assunto", "refs_citadas", "url_commit"], rows)


def etapa_github(args, out, repos):
    from concurrent.futures import ThreadPoolExecutor
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        sys.exit("Defina GITHUB_TOKEN (token pessoal do GitHub, sem escopos especiais).")
    cache = out / "cache"
    cache.mkdir(parents=True, exist_ok=True)

    def get(url):
        f = cache / (hashlib.sha1(url.encode()).hexdigest() + ".json")
        if f.exists():
            return json.loads(f.read_text(encoding="utf-8"))
        req = urllib.request.Request(url, headers={
            "Accept": "application/vnd.github+json", "User-Agent": "coleta-gof",
            "Authorization": f"Bearer {token}"})
        for _ in range(6):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    data = json.load(r)
                    rem, reset = r.headers.get("X-RateLimit-Remaining"), r.headers.get("X-RateLimit-Reset")
                    if rem is not None and int(rem) < 3 and reset:
                        time.sleep(max(int(reset) - time.time(), 0) + 5)
                f.write_text(json.dumps(data), encoding="utf-8")
                return data
            except urllib.error.HTTPError as e:
                if e.code in (404, 410):
                    f.write_text("null", encoding="utf-8")      # nao repetir consultas que deram 404
                    return None
                if e.code in (403, 429):
                    reset = e.headers.get("X-RateLimit-Reset")
                    time.sleep(min(max(int(reset) - time.time(), 0) + 5 if reset else 60, 3700))
                    continue
                raise
        return None

    # metadados dos repositorios (apoia criterios de inclusao/exclusao)
    meta = []
    for slug, _ in repos:
        d = get(f"https://api.github.com/repos/{slug}") or {}
        meta.append([slug, d.get("stargazers_count", ""), d.get("forks_count", ""),
                     d.get("archived", ""), d.get("fork", ""), d.get("created_at", ""),
                     d.get("pushed_at", ""), d.get("default_branch", ""),
                     (d.get("license") or {}).get("spdx_id", ""), d.get("language", "")])
    write_csv(out / "repos_metadados.csv", ["repositorio", "estrelas", "forks", "arquivado",
              "fork", "criado_em", "ultimo_push", "branch_padrao", "licenca", "linguagem"], meta)

    wanted = {s for s, _ in repos}
    commits = [c for c in read_csv_dicts(out / "commits_refactor.csv") if c["repositorio"] in wanted]
    if args.so_candidatos:
        keep = {(d["repositorio"], d["hash"]) for d in read_csv_dicts(out / "commits_diff.csv")
                if d["candidatos_no_codigo"] or d["candidatos_na_mensagem"]}
        commits = [c for c in commits if (c["repositorio"], c["hash"]) in keep]
    print(f"  {len(commits)} commits a processar com {args.workers} thread(s)")

    def work(c):
        prs, issues = [], []
        slug = c["repositorio"]
        try:
            cdate = parse_date(c["data"])
            queue = [n for n in c["refs_citadas"].split(",") if n]
            seen = set()
            while queue and len(seen) < MAX_REFS:
                n = queue.pop(0)
                if n in seen:
                    continue
                seen.add(n)
                o = get(f"https://api.github.com/repos/{slug}/issues/{n}")
                if not o:
                    continue
                created = parse_date(o["created_at"].replace("Z", "+00:00"))
                dias = (cdate - created).days
                user = (o.get("user") or {}).get("login", "")
                if "pull_request" in o:
                    prs.append([slug, c["hash"], n, o["title"], (o.get("body") or "")[:3000], user,
                                o["created_at"], o["html_url"]])
                    for k in ANY_REF.findall(o.get("body") or ""):   # issues citadas no PR
                        if k not in seen:
                            queue.append(k)
                else:
                    coms = ""
                    if o.get("comments") and not args.sem_comentarios:
                        lst = get(o["comments_url"] + "?per_page=30") or []
                        coms = " || ".join(f"{(x.get('user') or {}).get('login', '')}: {x.get('body', '')}"
                                           for x in lst)[:4000]
                    issues.append([slug, c["hash"], n, o["title"], (o.get("body") or "")[:3000], user,
                                   o["created_at"], dias, "sim" if 0 <= dias <= 60 else "nao",
                                   o.get("comments", 0), coms, o["html_url"]])
        except Exception as e:
            print(f"  {slug} {c['hash'][:8]}: ERRO {e}")
        return prs, issues

    prs, issues, done = [], [], 0
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        for p, i in ex.map(work, commits):
            prs += p
            issues += i
            done += 1
            if done % 25 == 0 or done == len(commits):
                print(f"  {done}/{len(commits)} commits processados", flush=True)
    write_csv(out / "prs.csv", ["repositorio", "hash_commit", "numero", "titulo", "descricao",
              "autor", "criado_em", "url"], prs)
    write_csv(out / "issues.csv", ["repositorio", "hash_commit", "numero", "titulo", "descricao",
              "autor", "criado_em", "dias_antes_do_commit", "dentro_de_60_dias",
              "n_comentarios", "comentarios", "url"], issues)


def etapa_diffs(args, out, repos):
    wanted = {s for s, _ in repos}
    rows = []
    for c in read_csv_dicts(out / "commits_refactor.csv"):
        slug = c["repositorio"]
        if slug not in wanted:
            continue
        g = out / "repos" / (slug_dir(slug) + ".git")
        try:
            patch = run_git(g, "show", "--patch", "--format=", "--no-color", "--no-renames", c["hash"])
            files = [x for x in run_git(g, "show", "--name-only", "--format=", "--no-renames",
                                        c["hash"]).splitlines() if x]
        except Exception as e:
            print(f"  {slug} {c['hash'][:8]}: ERRO {e}")
            continue
        d = out / "diffs" / slug_dir(slug)
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{c['hash'][:10]}.diff").write_text(patch[:args.max_diff_kb * 1024], encoding="utf-8")
        add = sum(1 for l in patch.splitlines() if l.startswith("+") and not l.startswith("+++"))
        rem = sum(1 for l in patch.splitlines() if l.startswith("-") and not l.startswith("---"))
        code = sorted({GOF_CLASS_SUFFIX[m.group(1)] for l in patch.splitlines()
                       for m in [RE_CLASS.match(l)] if m})
        msg = sorted({m.group(1).lower() for m in RE_MSG.finditer(c["assunto"] + "\n" + c["corpo"])})
        rows.append([slug, c["hash"], len(files), add, rem, ", ".join(code), ", ".join(msg),
                     "; ".join(files[:50])])
    write_csv(out / "commits_diff.csv", ["repositorio", "hash", "n_arquivos", "linhas_adicionadas",
              "linhas_removidas", "candidatos_no_codigo", "candidatos_na_mensagem", "arquivos"], rows)


def etapa_permanencia(args, out, repos):
    wanted = {s for s, _ in repos}
    cdata = {(c["repositorio"], c["hash"]): c for c in read_csv_dicts(out / "commits_refactor.csv")}
    rows, head_date = [], {}
    for d in read_csv_dicts(out / "commits_diff.csv"):
        slug, h = d["repositorio"], d["hash"]
        if slug not in wanted:
            continue
        g = out / "repos" / (slug_dir(slug) + ".git")
        if slug not in head_date:
            head_date[slug] = run_git(g, "log", "-1", "--format=%aI", "HEAD").strip()
        t0, tend = parse_date(cdata[(slug, h)]["data"]), parse_date(head_date[slug])
        for f in [x for x in d["arquivos"].split("; ") if x][:args.max_arquivos]:
            try:
                nxt = run_git(g, "log", "--reverse", "--no-merges", "--ancestry-path",
                              f"--format=%H{US}%aI{US}%s", f"{h}..HEAD", "--", f).splitlines()
                exists = bool(run_git(g, "ls-tree", "HEAD", "--", f).strip())
            except Exception as e:
                print(f"  {slug} {h[:8]} {f}: ERRO {e}")
                continue
            if nxt:
                nh, nd, ns = nxt[0].split(US)
                dias, cens = (parse_date(nd) - t0).days, "nao"
                row = [slug, h, f, t0.isoformat(), nh, nd, ns, dias, cens]
            else:
                row = [slug, h, f, t0.isoformat(), "", "", "", (tend - t0).days, "sim"]
            rows.append(row + ["sim" if exists else "nao", head_date[slug]])
    write_csv(out / "permanencia.csv", ["repositorio", "hash", "arquivo", "data_commit",
              "proxima_alteracao_hash", "proxima_alteracao_data", "proxima_alteracao_assunto",
              "dias", "censurado", "arquivo_existe_em_HEAD", "data_fim_periodo"], rows)
    print("  Obs.: 'censurado = sim' significa que o arquivo nao foi alterado ate o fim do periodo;"
          " 'dias' vai ate HEAD. A proxima alteracao e so um insumo: verifique manualmente se ela"
          " manteve, removeu ou substituiu o padrao.")


def etapa_anotacao(args, out, repos):
    wanted = {s for s, _ in repos}
    diff = {(d["repositorio"], d["hash"]): d for d in read_csv_dicts(out / "commits_diff.csv")}
    rows = []
    for c in read_csv_dicts(out / "commits_refactor.csv"):
        if c["repositorio"] not in wanted:
            continue
        d = diff.get((c["repositorio"], c["hash"]), {})
        cand = ", ".join(x for x in [d.get("candidatos_no_codigo", ""), d.get("candidatos_na_mensagem", "")] if x)
        rows.append([c["repositorio"], c["hash"], c["data"][:10], c["assunto"], c["url_commit"],
                     c["pr_no_assunto"], cand, "", "", "", "", "", "", "", ""])
    rows.sort(key=lambda r: (r[6] == "", r[0], r[2]))     # candidatos primeiro
    write_csv(out / "anotacao_manual.csv", ["repositorio", "hash", "data", "assunto", "url_commit",
              "pr", "candidatos_heuristica", "introduz_padrao_gof (s/n)", "padrao_gof_identificado",
              "evento_precedente (RQ1)", "motivo (RQ3)", "categoria_motivo", "revisor_1",
              "revisor_2", "observacao"], rows)


def etapa_resumo(args, out, repos, header, body, enc):
    tri = {r["repositorio"]: r for r in read_csv_dicts(out / "triagem.csv")}
    cand = {}
    p = out / "commits_diff.csv"
    if p.exists():
        for d in read_csv_dicts(p):
            cnt = cand.setdefault(d["repositorio"], Counter())
            nomes = {x.strip().title() for x in
                     (d["candidatos_no_codigo"] + "," + d["candidatos_na_mensagem"]).split(",") if x.strip()}
            for x in nomes:                       # conta cada commit uma vez por padrao
                cnt[x] += 1
    new = []
    for r in body:
        r = (r + [""] * 8)[:8]
        slug = r[0].strip()
        t = tri.get(slug)
        if t and t["commits_refactor"] != "":
            r[6] = ", ".join(f"{k} ({v})" for k, v in cand.get(slug, Counter()).most_common(5))
            r[7] = f"{t['commits_refactor']} commits 'refactor:' de {t['commits_sem_merge']} ({t['pct_refactor']}%)"
        elif t:
            r[7] = "falha na coleta: " + t["erro"]
        new.append(r)
    path = out / "repos_preenchido.csv"
    with open(path, "w", newline="", encoding=enc if enc != "utf-8-sig" else "utf-8-sig",
              errors="replace") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(header)
        w.writerows(new)
    print(f"  -> {path} (candidatos = heuristica; confirme manualmente)")


# ----------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("etapa", choices=["triagem", "commits", "github", "diffs", "permanencia",
                                      "anotacao", "resumo", "tudo"])
    ap.add_argument("--csv", required=True, help="planilha de repositorios (separador ;)")
    ap.add_argument("--out", default="dados", help="pasta de saida")
    ap.add_argument("--repos", nargs="*", help="processar so estes repositorios (owner/nome)")
    ap.add_argument("--since", help="data inicial do periodo, ex.: 2020-01-01")
    ap.add_argument("--until", help="data final do periodo, ex.: 2026-10-31")
    ap.add_argument("--max-por-repo", type=int, default=0, help="limite de commits refactor: por repositorio")
    ap.add_argument("--max-arquivos", type=int, default=20, help="arquivos por commit na etapa permanencia")
    ap.add_argument("--max-diff-kb", type=int, default=300, help="tamanho maximo do .diff salvo")
    ap.add_argument("--full-clone", action="store_true", help="clone completo (sem --filter=blob:none)")
    ap.add_argument("--so-candidatos", action="store_true",
                    help="github: so commits com padrao GoF candidato (exige a etapa diffs pronta)")
    ap.add_argument("--workers", type=int, default=4, help="github: requisicoes em paralelo")
    ap.add_argument("--sem-comentarios", action="store_true", help="github: nao baixar comentarios das issues")
    ap.add_argument("--ignore-case", action="store_true", help="aceitar 'Refactor:' alem de 'refactor:'")
    args = ap.parse_args()

    out = Path(args.out)
    header, body, enc = read_repos(args.csv)
    repos = selected_repos(args, body)
    print(f"{len(repos)} repositorio(s) selecionado(s); saida em {out}/")
    seq = {"tudo": ["triagem", "commits", "diffs", "permanencia", "anotacao", "resumo"]}.get(
        args.etapa, [args.etapa])
    for e in seq:
        print(f"[{e}]")
        if e == "resumo":
            etapa_resumo(args, out, repos, header, body, enc)
        else:
            {"triagem": etapa_triagem, "commits": etapa_commits, "github": etapa_github,
             "diffs": etapa_diffs, "permanencia": etapa_permanencia,
             "anotacao": etapa_anotacao}[e](args, out, repos)


if __name__ == "__main__":
    main()
