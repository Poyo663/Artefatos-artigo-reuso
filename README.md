# Quando os padrões de projeto são introduzidos? Um estudo de refatorações em projetos open source

Repositório de artefatos do estudo desenvolvido na disciplina de Reuso de Software, Universidade Federal do Ceará (UFC), campus Quixadá.

**Autores:** Maria Gabrielle de Oliveira Peixoto, Jefferson de Azevedo Maciel, Monalisa Silva Bezerra, Kénnia Taisa Silva Santos e Gustavo Gomes Sousa.

## 1. Sobre o estudo

O objetivo da pesquisa é caracterizar refatorações que envolvem a introdução de padrões de projeto GoF em projetos open source desenvolvidos em Python, sob a perspectiva do reuso de conhecimento de projeto. O método adotado é a mineração de repositórios de software, combinando análise quantitativa das ocorrências e análise qualitativa do histórico de desenvolvimento.

### Questões de pesquisa

- **RQ1:** Quais são as motivações para a introdução de padrões GoF durante refatorações de código em projetos open source?
- **RQ2:** Por quanto tempo as mudanças introduzidas pelas refatorações de código permanecem efetivas?

A análise temporal da RQ2 foi delimitada ao repositório Poetry. As alterações posteriores nos arquivos constituem um indicador indireto da evolução do código, não uma medida direta da permanência dos padrões GoF.

## 2. Disponibilidade dos artefatos

Este README descreve o protocolo e fornece comandos de referência para repetir a coleta e a análise manual. Os comandos ilustram uma forma de operacionalizar o procedimento e não devem ser interpretados como scripts originalmente executados pela equipe.

Para uma reprodução exata, devem ser publicados os seguintes artefatos e metadados:

| Artefato | Conteúdo |
| --- | --- |
| Lista de repositórios | Identificação, URL, linguagem, licença e volume de commits registrados. A amostra inicial consta no Apêndice A deste README. |
| Registro da coleta | Data de coleta, branch/ref analisada, hash da revisão final de cada repositório, versões das ferramentas e filtros aplicados. |
| Base de commits | Hashes, datas, mensagens, repositórios e justificativas de inclusão/exclusão. |
| Base de ocorrências | Padrão identificado em cada commit, arquivos e componentes envolvidos, evidência e classificação. |
| Evidências qualitativas | Links de commits, pull requests e issues e registros das motivações documentadas ou inferidas. |
| Base da análise temporal | Registros dos arquivos do Poetry, datas de refatoração e alterações posteriores e intervalos observados. |
| Scripts, se utilizados | Código de coleta ou análise, dependências, versões e instruções de execução. |

**Estado da reprodução:** as datas e revisões exatas de coleta, os hashes dos commits selecionados, as bases de classificação e eventuais scripts originais precisam ser disponibilizados para permitir a reprodução integral dos resultados. Sem esses materiais, é possível replicar o procedimento, mas não garantir a obtenção dos mesmos valores.

## 3. Pré-requisitos

- Git instalado e acesso aos repositórios públicos do GitHub.
- Terminal Bash (Linux/macOS ou Git Bash no Windows).
- Planilha eletrônica ou editor de arquivos TSV/CSV para organizar os registros.
- Conhecimento básico de Python, orientação a objetos e padrões de projeto GoF.

Verifique a instalação do Git:

```bash
git --version
```

Python é a linguagem dos projetos investigados; não é necessário instalar dependências ou executar os projetos para realizar a inspeção manual do histórico. Não execute código de terceiros apenas para coletar os dados.

## 4. Reprodução da coleta

### 4.1. Obter o repositório de artefatos

```bash
git clone https://github.com/Poyo663/Artefatos-artigo-reuso.git
cd Artefatos-artigo-reuso
mkdir -p dados/coleta
```

### 4.2. Selecionar os repositórios

Utilize os 50 repositórios do Apêndice A. A seleção inicial considerou projetos públicos, desenvolvidos em Python e com histórico de desenvolvimento acessível. Na etapa seguinte, foram buscados commits com evidências de refatoração, especialmente os associados ao prefixo `refactor:`.

Registre a identificação de cada projeto, a revisão final consultada e a data da coleta. Para reproduzir os resultados originais, utilize os mesmos recortes temporais, revisões, branches e filtros da pesquisa.

### 4.3. Obter o histórico Git

Exemplo para o Poetry (repita o procedimento para os demais repositórios, alterando a variável `REPO`):

```bash
REPO=python-poetry/poetry
DEST="dados/coleta/$REPO"

mkdir -p "$(dirname "$DEST")"
git clone "https://github.com/$REPO.git" "$DEST"

git -C "$DEST" rev-parse HEAD
git -C "$DEST" branch --show-current
git -C "$DEST" rev-list --count HEAD
```

O comando `rev-parse HEAD` informa o hash da revisão obtida no momento da nova coleta. Para repetir o estudo original, substitua esse hash pela revisão registrada pela equipe.

### 4.4. Localizar os commits de refatoração

A estratégia principal do estudo utiliza o prefixo `refactor:` na mensagem dos commits. O comando abaixo exemplifica a busca no assunto da mensagem, a partir da revisão selecionada.

```bash
REVISAO=$(git -C "$DEST" rev-parse HEAD)

git -C "$DEST" log "$REVISAO" --format='%H%x09%cI%x09%s' \
    | awk -F '\t' '$3 ~ /^refactor:/' \
    > "dados/coleta/${REPO//\//_}_refatoracoes.tsv"
```

Substitua o valor de `REVISAO` pelo hash registrado na coleta original, quando disponível. O arquivo TSV gerado contém hash, data do committer (ISO 8601) e assunto do commit.

Conte os registros:

```bash
wc -l "dados/coleta/${REPO//\//_}_refatoracoes.tsv"
```

Se a coleta original também incluiu prefixos similares, registre a expressão utilizada e reproduza o mesmo filtro. O prefixo, por si só, não comprova a introdução de um padrão GoF.

### 4.5. Examinar o contexto das refatorações

Para cada commit candidato, consulte a mensagem completa, os arquivos modificados e o histórico associado:

```bash
read -r -p "Informe o hash do commit: " COMMIT
git -C "$DEST" show --stat "$COMMIT"
git -C "$DEST" show "$COMMIT"
git -C "$DEST" diff "$COMMIT^" "$COMMIT"
```

Para commits de merge, registre qual versão anterior foi adotada na comparação. No caso de commits sem pai, utilize uma comparação apropriada com a versão inicial.

Consulte também no GitHub os pull requests e as issues efetivamente associados à refatoração. A pesquisa considera uma janela temporal de dois meses anteriores à alteração para localizar discussões e decisões relacionadas. Registre a regra exata de cálculo e os limites da janela utilizados. A proximidade das datas não é suficiente para estabelecer relação causal.

## 5. Identificação e classificação dos padrões GoF

Compare os trechos anteriores e posteriores ao commit para verificar se há evidências de introdução de um padrão. Classifique cada ocorrência conforme o catálogo de Gamma et al. em padrões criacionais, estruturais ou comportamentais, considerando:

1. O problema de projeto solucionado.
2. As responsabilidades e as relações entre os componentes.
3. A estrutura e o comportamento da solução implementada.
4. As particularidades de Python, como tipagem dinâmica, duck typing e funções de primeira classe.
5. A evidência de introdução do padrão, em vez da simples alteração de uma implementação já existente.

Registre cada ocorrência individualmente. Um mesmo commit pode conter mais de uma ocorrência, razão pela qual a quantidade de padrões identificados pode superar a quantidade de commits selecionados.

Na categoria originalmente denominada **Factory**, diferencie Factory Method, Abstract Factory e outras soluções de criação de objetos. Fábricas simples e funções de criação não devem ser classificadas automaticamente como padrões GoF. As 18 ocorrências classificadas genericamente como Factory permanecem pendentes de revisão.

## 6. Análise qualitativa da RQ1

Examine as mensagens de commits, descrições de pull requests, discussões em issues e alterações no código. Diferencie o evento de desenvolvimento associado à refatoração da motivação para a introdução do padrão.

### Categorias propostas para os eventos

- Correção de defeitos.
- Implementação de funcionalidades.
- Reestruturação do código.
- Alteração arquitetural.
- Manutenção de testes.
- Atualização tecnológica.
- Outros ou não identificado.

### Categorias propostas para as motivações

- Melhoria da manutenibilidade.
- Melhoria da legibilidade.
- Redução do acoplamento.
- Aumento da flexibilidade.
- Reuso de software ou conhecimento de projeto.
- Simplificação da criação de objetos.
- Melhoria da testabilidade.
- Melhoria de desempenho.
- Eliminação de duplicação.
- Outras ou não identificada.

As categorias constituem um esquema proposto para organizar a classificação. A frequência de padrões não comprova as motivações dos desenvolvedores. Registre a evidência que sustenta cada classificação e se a motivação foi explicitamente documentada, inferida ou não identificada. Caso sejam utilizadas classificações múltiplas, registre a unidade de análise e informe que a soma das categorias pode superar o número de ocorrências.

## 7. Análise temporal da RQ2

A análise temporal reportada no artigo foi realizada exclusivamente no repositório Poetry.

Para reproduzir o procedimento:

1. Identifique os commits de refatoração e os respectivos arquivos.
2. Registre o hash e a data da refatoração de cada arquivo.
3. Consulte o histórico posterior até o limite temporal definido para o estudo.
4. Identifique os arquivos com novas alterações.
5. Registre a data da nova alteração considerada e calcule o intervalo em dias.
6. Investigue qualitativamente a natureza das alterações posteriores.
7. Registre arquivos sem alteração observada separadamente; não atribua duração zero a esses casos.

Exemplo de consulta das alterações posteriores a um commit até a revisão selecionada, para um arquivo específico:

```bash
read -r -p "Informe o caminho do arquivo: " ARQUIVO
git -C "$DEST" log --reverse --ancestry-path "$COMMIT..$REVISAO" \
    --format='%H%x09%cI%x09%s' -- "$ARQUIVO"
```

Considere renomeações ou movimentações de arquivos na inspeção do histórico. Para reproduzir os valores originais, utilize a mesma regra da equipe para selecionar o commit posterior de referência e para contabilizar arquivos com múltiplas refatorações.

**Limitação:** uma alteração posterior em um arquivo não significa que um padrão foi removido ou deixou de ser efetivo. O acompanhamento individual das estruturas dos padrões ao longo das versões é necessário para determinar se foram mantidos, modificados, substituídos ou removidos. Essa análise complementar não deve ser confundida com a medida temporal reportada.

## 8. Organização dos dados

Uma estrutura recomendada para registrar e compartilhar as evidências é:

| Base | Campos mínimos |
| --- | --- |
| Repositórios | Identificador, URL, licença, linguagem, data da coleta, branch, hash final e total de commits. |
| Commits | Repositório, hash, data, assunto, situação de seleção e justificativa. |
| Ocorrências | Identificador único, repositório, hash de introdução, padrão/categoria, arquivo, evidência e observações. |
| Contexto | Identificador da ocorrência, categoria de evento, categoria de motivação, fonte, link e tipo de evidência. |
| Temporal | Repositório, arquivo, hash e data da refatoração, hash e data da alteração posterior, intervalo em dias e observações. |

A estrutura de arquivos recomendada para publicação futura é:

```text
Artefatos-artigo-reuso/
├── README.md
├── dados/
│   ├── repositorios.csv
│   ├── commits.csv
│   ├── ocorrencias.csv
│   ├── contexto.csv
│   └── analise_temporal.csv
├── scripts/           # Se houver scripts utilizados
└── resultados/        # Tabelas e gráficos
```

Os nomes acima são uma proposta de organização dos artefatos; não indicam que esses arquivos já estejam disponíveis no repositório.

## 9. Análise dos resultados

Para a RQ1, calcule a frequência absoluta e relativa das ocorrências por padrão:

`percentual = (ocorrências do padrão / total de ocorrências) × 100`

Se a classificação das motivações for aplicada, contabilize as categorias separadamente e informe a quantidade de ocorrências sem motivação identificada.

Para a RQ2, calcule a proporção de arquivos modificados posteriormente e o intervalo médio observado, respeitando a unidade e os critérios de análise:

`percentual de arquivos modificados = (arquivos modificados / arquivos refatorados) × 100`

### Valores reportados no artigo (referência para conferência)

| Indicador | Valor |
| --- | ---: |
| Repositórios na amostra inicial | 50 |
| Commits de refatoração analisados | Mais de 5.000 |
| Commits selecionados com evidências de padrões | 204 |
| Ocorrências inicialmente classificadas | 227 |
| Ocorrências de Builder | 119 (52,4%) |
| Ocorrências genericamente classificadas como Factory | 18 (pendentes de revisão) |
| Ocorrências de Decorator | 15 |
| Arquivos refatorados no Poetry | 203 |
| Arquivos modificados posteriormente no Poetry | 183 (90,15%) |
| Intervalo médio até nova alteração no arquivo | 46 dias |

Esses valores correspondem à classificação inicial reportada, não a uma nova execução. Os totais e percentuais devem ser atualizados caso a revisão da categoria Factory altere a contagem de padrões GoF.

## 10. Limitações e condições de reprodutibilidade

- A seleção de projetos Python e a busca por mensagens com prefixo de refatoração limitam a generalização dos resultados.
- A identificação e a classificação manual dos padrões e das motivações estão sujeitas à subjetividade.
- Nem todas as decisões de projeto são documentadas no GitHub; não se deve inferir como confirmada uma motivação sem evidência.
- A janela de dois meses pode excluir discussões anteriores relevantes.
- O histórico público dos projetos pode evoluir após a coleta.
- A análise temporal foi restrita ao Poetry e não determina a duração efetiva dos padrões GoF.
- A reprodução exata depende da disponibilização das revisões, datas, conjuntos de commits e evidências originais.

## Referências

- Gamma, E.; Helm, R.; Johnson, R.; Vlissides, J. *Design Patterns: Elements of Reusable Object-Oriented Software*. Addison-Wesley, 1995.
- Pantiuchina, J. et al. *Why Developers Refactor Source Code: A Mining-based Study*. ACM Transactions on Software Engineering and Methodology, 2020. https://doi.org/10.1145/3408302
- Paixão, M. et al. *Behind the Intents: An In-depth Empirical Study on Software Refactoring in Modern Code Review*. MSR, 2020. https://doi.org/10.1145/3379597.3387475
- Documentação oficial do Git: https://git-scm.com/docs
- Documentação oficial do Python: https://docs.python.org/3/

## Apêndice A — Repositórios selecionados

A lista abaixo reproduz o levantamento fornecido pela equipe. Todos os projetos foram classificados como Python. A quantidade de commits corresponde ao levantamento inicial, e não à quantidade filtrada de commits de refatoração. As licenças são as registradas nesse levantamento; consulte os arquivos de licença dos projetos para condições de redistribuição.

| Repositório | Licença registrada | Commits registrados |
| --- | --- | ---: |
| [spesmilo/electrum](https://github.com/spesmilo/electrum) | MIT | 21.098 |
| [sympy/sympy](https://github.com/sympy/sympy) | BSD-3-Clause | 63.625 |
| [nvaccess/nvda](https://github.com/nvaccess/nvda) | GPL-2.0-or-later, com exceções | 25.891 |
| [pypa/pip](https://github.com/pypa/pip) | MIT | 16.501 |
| [google/adk-python](https://github.com/google/adk-python) | Apache-2.0 | 5.349 |
| [wagtail/wagtail](https://github.com/wagtail/wagtail) | BSD-3-Clause | 20.903 |
| [dask/distributed](https://github.com/dask/distributed) | BSD-3-Clause | 6.219 |
| [pygments/pygments](https://github.com/pygments/pygments) | BSD-2-Clause | 7.276 |
| [qutebrowser/qutebrowser](https://github.com/qutebrowser/qutebrowser) | GPL-3.0 | 25.883 |
| [aiidateam/aiida-core](https://github.com/aiidateam/aiida-core) | MIT | 12.725 |
| [apache/airflow](https://github.com/apache/airflow) | Apache-2.0 | 43.385 |
| [beetbox/beets](https://github.com/beetbox/beets) | MIT | 15.736 |
| [cloud-custodian/cloud-custodian](https://github.com/cloud-custodian/cloud-custodian) | Apache-2.0 | 5.372 |
| [dagster-io/dagster](https://github.com/dagster-io/dagster) | Apache-2.0 | 28.260 |
| [mesonbuild/meson](https://github.com/mesonbuild/meson) | Apache-2.0 | 18.155 |
| [mne-tools/mne-python](https://github.com/mne-tools/mne-python) | BSD-3-Clause | 19.200 |
| [numba/numba](https://github.com/numba/numba) | BSD-2-Clause | 28.610 |
| [PrefectHQ/prefect](https://github.com/PrefectHQ/prefect) | Apache-2.0 | 22.600 |
| [pydata/xarray](https://github.com/pydata/xarray) | Apache-2.0 | 6.752 |
| [scipy/scipy](https://github.com/scipy/scipy) | BSD-3-Clause | 38.644 |
| [sphinx-doc/sphinx](https://github.com/sphinx-doc/sphinx) | BSD-2-Clause | 22.461 |
| [ansible/ansible](https://github.com/ansible/ansible) | GPL-3.0 | 55.633 |
| [ArchipelagoMW/Archipelago](https://github.com/ArchipelagoMW/Archipelago) | MIT | 8.592 |
| [astropy/astropy](https://github.com/astropy/astropy) | BSD-3-Clause | 42.247 |
| [celery/celery](https://github.com/celery/celery) | BSD-3-Clause | 13.546 |
| [ckan/ckan](https://github.com/ckan/ckan) | AGPL-3.0-or-later | 28.696 |
| [conda/conda](https://github.com/conda/conda) | BSD-3-Clause | 18.278 |
| [frappe/frappe](https://github.com/frappe/frappe) | MIT | 71.741 |
| [holoviz/panel](https://github.com/holoviz/panel) | BSD-3-Clause | 5.498 |
| [home-assistant/core](https://github.com/home-assistant/core) | Apache-2.0 | 125.244 |
| [huggingface/transformers](https://github.com/huggingface/transformers) | Apache-2.0 | 24.987 |
| [internetarchive/openlibrary](https://github.com/internetarchive/openlibrary) | AGPL-3.0 | 24.121 |
| [ipython/ipython](https://github.com/ipython/ipython) | BSD-3-Clause | 28.775 |
| [marimo-team/marimo](https://github.com/marimo-team/marimo) | Apache-2.0 | 7.473 |
| [mlflow/mlflow](https://github.com/mlflow/mlflow) | Apache-2.0 | 14.676 |
| [pandas-dev/pandas](https://github.com/pandas-dev/pandas) | BSD-3-Clause | 39.933 |
| [paramiko/paramiko](https://github.com/paramiko/paramiko) | LGPL-2.1 | 4.086 |
| [pydantic/pydantic](https://github.com/pydantic/pydantic) | MIT | 5.967 |
| [pytest-dev/pytest](https://github.com/pytest-dev/pytest) | MIT | 17.929 |
| [python-poetry/poetry](https://github.com/python-poetry/poetry) | MIT | 3.928 |
| [python/mypy](https://github.com/python/mypy) | MIT | 14.052 |
| [saltstack/salt](https://github.com/saltstack/salt) | Apache-2.0 | 126.704 |
| [scikit-image/scikit-image](https://github.com/scikit-image/scikit-image) | BSD-3-Clause | 14.756 |
| [scikit-learn/scikit-learn](https://github.com/scikit-learn/scikit-learn) | BSD-3-Clause | 34.192 |
| [sktime/sktime](https://github.com/sktime/sktime) | BSD-3-Clause | 6.631 |
| [statsmodels/statsmodels](https://github.com/statsmodels/statsmodels) | BSD-3-Clause | 19.655 |
| [yt-dlp/yt-dlp](https://github.com/yt-dlp/yt-dlp) | Unlicense | 24.064 |
| [zulip/zulip](https://github.com/zulip/zulip) | Apache-2.0 | 72.401 |
| [mikf/gallery-dl](https://github.com/mikf/gallery-dl) | GPL-2.0 | 8.010 |
| [ranger/ranger](https://github.com/ranger/ranger) | GPL-3.0 | 5.319 |

**Repositório de artefatos:** [Poyo663/Artefatos-artigo-reuso](https://github.com/Poyo663/Artefatos-artigo-reuso).
