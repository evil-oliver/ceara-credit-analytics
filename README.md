# Ceará Credit Analytics

**Observatório de Crédito e Desenvolvimento Regional**

**Autores:** Lucyana Sousa e Evilasio Oliveira

Projeto final do módulo de Python para Dados — Digital College.

[**Acessar o dashboard publicado**](https://ceara-credit-analytics.streamlit.app/) · [Repositório GitHub](https://github.com/evil-oliver/ceara-credit-analytics)

## 1. Contexto e objetivo

O crédito é um importante instrumento de desenvolvimento econômico. A concentração das operações financeiras em determinadas localidades e as diferenças na presença bancária motivam uma investigação sobre a distribuição regional do crédito no Ceará.

O projeto integra dados públicos para analisar a evolução e a distribuição da **carteira de crédito registrada pelas instituições financeiras**, comparando Fortaleza, os demais municípios da Região Metropolitana de Fortaleza (RMF) e o Interior, com detalhamento das 14 regiões de planejamento e dos 184 municípios.

O tema está relacionado à atuação profissional na área de crédito e desenvolvimento regional. A proposta é produzir informações acessíveis para estudantes, gestores e demais interessados em economia, sem utilizar dados pessoais ou informações internas de clientes.

### Perguntas de negócio

1. Como evoluiu a carteira de crédito registrada no Ceará entre janeiro de 2024 e setembro de 2026?
2. Quais municípios e regiões concentram os maiores saldos de crédito, e como essa concentração se compara à distribuição da população?
3. Onde está concentrada a rede de agências informadas e quais instituições se destacam pela carteira registrada?
4. Uma maior presença de agências por habitante está associada a um maior saldo de crédito por habitante? (Análise diagnóstica.)

A quarta pergunta investiga um possível fator associado às diferenças territoriais. O resultado não estabelece uma relação de causa e efeito. A taxa Selic complementa a análise como indicador do contexto econômico nacional.

## 2. Escopo e fontes de dados

| Fonte pública | Dados utilizados | Referência |
|---|---|---|
| [Banco Central — ESTBAN](https://www.bcb.gov.br/estatisticas/estatisticabancariamunicipios) | Saldo de operações de crédito (verbete 160), instituições e agências informadas por município | Mensal |
| [Banco Central — SGS](https://www3.bcb.gov.br/sgspub/) | Taxa Selic, expressa em percentual ao ano | Série histórica, organizada mensalmente |
| [IBGE — SIDRA, tabela 6579](https://sidra.ibge.gov.br/tabela/6579) | População residente estimada, variável 9324 | 2025 |

A classificação territorial adotada no projeto distingue a capital, os demais municípios da RMF e o Interior, além de organizar os municípios nas 14 regiões de planejamento.

**Período analítico:** janeiro de 2024 a setembro de 2026 (33 meses).  
**Abrangência territorial:** 184 municípios do Ceará.

A população de 2025 é utilizada como referência constante durante todo o período. Os valores monetários são nominais, sem correção pela inflação.

## 3. Arquitetura

```mermaid
flowchart TD
    A[Dados públicos: BCB e IBGE] --> B[Coleta e arquivos brutos]
    B --> C[Limpeza e transformação com Pandas]
    C --> D[Arquivos CSV tratados e base analítica]
    D --> E[SQLAlchemy e df.to_sql]
    E --> F[PostgreSQL local]
    E --> G[SQLite]
    G --> H[Análise exploratória e diagnóstica]
    G --> I[Dashboard Streamlit e Plotly]
    H --> I
    I --> J[GitHub e Streamlit Community Cloud]
```

O PostgreSQL foi utilizado no ambiente de desenvolvimento. O SQLite foi escolhido para a publicação por ser um banco baseado em arquivo, sem depender de um servidor PostgreSQL local ou de credenciais na nuvem.

## 4. Estrutura do projeto

A estrutura abaixo representa os componentes desenvolvidos localmente. A versão publicada do aplicativo necessita do arquivo `app.py`, do banco SQLite, das dependências e da configuração visual. Os notebooks e dados tratados foram publicados após revisão de segurança.

```text
ceara-credit-analytics/
├── .gitignore
├── .streamlit/
│   └── config.toml
├── dados/
│   ├── brutos/                      # Dados originais (ambiente local)
│   └── tratados/
│       ├── estban_historico.csv
│       ├── estban_tratado.csv
│       ├── populacao_tratada.csv
│       ├── selic_tratada.csv
│       ├── selic_mensal.csv
│       └── base_analitica.csv
├── banco/
│   └── ceara_credit.db
├── docs/
├── 01_coleta_dados.ipynb
├── 02_tratamento_dados.ipynb
├── 03_carga_banco.ipynb
├── analise.ipynb
├── app.py
├── requirements.txt
└── README.md
```

O ambiente virtual `.cred/`, as credenciais, os arquivos de cache e os dados brutos ficam fora do versionamento. Os arquivos geográficos experimentais não são necessários ao dashboard final.

## 5. Coleta, tratamento e qualidade

### Coleta

- Consulta às fontes públicas, com preservação local dos dados originais.
- Conversão das respostas das APIs em DataFrames Pandas e exportação para CSV.
- Leitura dos arquivos mensais ESTBAN, disponibilizados em arquivos compactados.
- Coleta inicial de 64 referências mensais ESTBAN, de junho de 2021 a setembro de 2026. As referências de outubro e novembro de 2026 não estavam disponíveis na tentativa de coleta.

### Decisões de limpeza

| Situação encontrada | Tratamento adotado |
|---|---|
| Datas e valores originalmente textuais | Padronização dos tipos e conversão dos valores numéricos. |
| Diferentes formatos de referência temporal | Criação da chave `ano_mes` no formato AAAA-MM para integrar as fontes. |
| Códigos IBGE inconsistentes ou ausentes | Padronização dos códigos e recuperação pelo nome normalizado do município; revisão de divergências de nomenclatura. |
| Saldos ausentes no histórico | Identificação de 285 registros com saldo nulo: 1 em setembro/2022, 11 em junho/2023 e 273 em julho/2023. |
| Escolha de um período consistente | Delimitação para janeiro/2024 a setembro/2026, sem imputar saldos ausentes dos meses históricos problemáticos. |
| Municípios sem registros ESTBAN | Preservação dos 184 municípios na base analítica, mantendo valores não informados como nulos, e criação de um indicador de cobertura. |
| Risco de registros repetidos | Verificação de duplicidades nas chaves utilizadas e validação das dimensões. |

A ausência de valores em determinados meses históricos não permite concluir que as instituições deixaram de enviar dados. A causa específica não foi estabelecida no projeto.

### Integração

1. Agregação da ESTBAN por município e mês, somando os saldos e as quantidades de agências informadas.
2. Contagem das instituições distintas por município e mês.
3. Cruzamento dos 184 municípios com os 33 meses da série Selic (`cross join`).
4. Integração dos registros bancários por código IBGE e competência (`left join`), preservando os municípios sem informação.
5. Cálculo dos indicadores de crédito por habitante e agências por 10 mil habitantes.
6. Conferência da soma dos saldos antes e depois da agregação, com diferença igual a zero.

### Resultados das validações

| Verificação | Resultado |
|---|---:|
| Registros ESTBAN tratados | 8.421 |
| Municípios com alguma informação ESTBAN no período | 94 |
| Registros ESTBAN agregados por município/mês | 2.903 |
| Municípios na base analítica | 184 |
| Regiões de planejamento | 14 |
| Meses | 33 |
| Linhas da base analítica (184 × 33) | 6.072 |
| Linhas município/mês com registro bancário | 2.903 |
| Linhas município/mês sem registro bancário | 3.169 |
| Nulos nos campos essenciais da ESTBAN tratada no período final | 0 |
| Duplicidades na chave validada da ESTBAN tratada | 0 |

A base analítica contém intencionalmente valores nulos nos campos bancários dos municípios sem registro. Os números de cobertura variam conforme o mês.

## 6. Banco de dados

O notebook `03_carga_banco.ipynb` utiliza SQLAlchemy e `df.to_sql()` para carregar as quatro tabelas no PostgreSQL e no SQLite.

| Tabela | Granularidade | Linhas validadas em cada banco |
|---|---|---:|
| `estban` | Instituição, município e mês | 8.421 |
| `populacao` | Município | 184 |
| `selic` | Mês | 33 |
| `base_analitica` | Município e mês | 6.072 |

Exemplo de consulta SQL para validar a carga:

```sql
SELECT
    COUNT(*) AS total_registros,
    COUNT(DISTINCT codigo_ibge) AS municipios,
    COUNT(DISTINCT regiao_planejamento) AS regioes,
    COUNT(DISTINCT ano_mes) AS meses,
    COUNT(saldo_credito) AS registros_com_credito
FROM base_analitica;
```

Resultado: 6.072 registros, 184 municípios, 14 regiões, 33 meses e 2.903 registros com saldo informado.

## 7. Dicionário de dados — base analítica

| Campo | Descrição |
|---|---|
| `codigo_ibge` | Identificador do município (sete dígitos). |
| `municipio` | Nome padronizado do município. |
| `populacao_2025` | Estimativa populacional de 2025. |
| `grupo_territorial` | Capital, demais municípios metropolitanos ou Interior. |
| `regiao_planejamento` | Região de planejamento do Ceará. |
| `ano` | Ano de referência. |
| `mes` | Mês de referência (1 a 12). |
| `ano_mes` | Competência no formato AAAA-MM. |
| `taxa_selic` | Taxa Selic de referência mensal (% a.a.). |
| `saldo_credito` | Saldo registrado de operações de crédito (R$). |
| `qtd_agencias` | Quantidade de agências informadas. |
| `qtd_instituicoes` | Instituições distintas com registro no município/mês. |
| `status_cobertura_estban` | Com registro ou Sem registro. |
| `credito_per_capita` | Saldo municipal dividido pela população de 2025 (R$ por habitante). |
| `agencias_10_mil_hab` | Agências informadas por 10 mil habitantes. |

## 8. Regras de negócio e interpretações

- **Carteira de crédito:** estoque de operações registrado em uma data de referência, e não o total de crédito liberado durante o mês.
- **Crédito por habitante:** para um território, divide-se a soma dos saldos informados pela população total estimada dos municípios selecionados. Não é a média simples dos indicadores municipais nem a dívida média das pessoas.
- **Presença bancária:** quantidade de agências informadas na fonte. A densidade é calculada por (agências ÷ população) × 10.000.
- **Instituições:** contagem distinta do identificador CNPJ na tabela ESTBAN; não se somam as contagens municipais para calcular o total estadual.
- **Variação percentual:** (saldo final ÷ saldo inicial − 1) × 100, respeitando a disponibilidade dos dados. Para o ranking de crescimento municipal, o saldo inicial deve ser positivo.
- **Ranking institucional:** saldo do último mês selecionado ou média dos saldos mensais com registros. Não se somam estoques de meses diferentes.
- **Cobertura:** quantidade de municípios com saldo informado no mês em relação ao total de municípios selecionados. Ausência de registro não significa ausência de crédito.

A análise considera as operações agregadas, sem distinguir pessoas físicas de jurídicas. O local de contabilização bancária não identifica necessariamente o município de residência do tomador.

## 9. Análise exploratória e principais resultados

O notebook `analise.ipynb` reúne a exploração das informações e o dashboard apresenta as comparações de forma interativa.

Os resultados abaixo correspondem ao recorte estadual integral, sem filtros, e à referência mais recente da base (setembro de 2026), salvo quando indicado.

| Indicador | Resultado |
|---|---:|
| Carteira registrada em janeiro de 2024 | R$ 65,22 bilhões |
| Carteira registrada em setembro de 2026 | R$ 80,56 bilhões |
| Variação nominal entre as duas referências | +23,5% |
| Crédito por habitante (setembro/2026) | R$ 8.691,37 |
| Agências informadas (setembro/2026) | 365 |
| Instituições financeiras distintas (setembro/2026) | 13 |
| Municípios com registro (setembro/2026) | 85 de 184 |
| População estimada do Ceará utilizada | 9.268.836 |

### Ranking das instituições — setembro de 2026

| Instituição | Saldo aproximado |
|---|---:|
| Caixa Econômica Federal | R$ 35,79 bilhões |
| Banco do Brasil | R$ 23,36 bilhões |
| Banco do Nordeste | R$ 10,66 bilhões |
| Itaú Unibanco | R$ 4,76 bilhões |
| Santander | R$ 3,93 bilhões |

As cinco maiores instituições concentram aproximadamente 97,4% da carteira registrada. O Banco do Brasil apresenta registros em 77 municípios.

**Conciliação de qualidade:** a consulta SQL confirmou que a ESTBAN e a base analítica somavam exatamente R$ 80.558.928.648,00 na referência 09/2026, sem diferença. A divergência no ranking do aplicativo foi causada pela exclusão indevida do identificador ESTBAN `00000000`, associado ao Banco do Brasil. A regra foi corrigida para preservar esse registro válido, sem alterar as bases.

### Distribuição territorial da carteira — setembro de 2026

| Território | Saldo aproximado | Participação |
|---|---:|---:|
| Fortaleza | R$ 51,63 bilhões | 64,1% |
| Demais municípios da RMF | R$ 9,72 bilhões | 12,1% |
| Interior | R$ 19,21 bilhões | 23,8% |

Fortaleza concentra a maior parcela do saldo registrado. Essa concentração pode refletir características econômicas, a estrutura bancária e a localização contábil das operações, entre outros fatores; não comprova que os moradores da capital tenham individualmente maior acesso ao crédito.

No diagnóstico municipal, a correlação de Pearson entre agências por 10 mil habitantes e crédito por habitante foi de aproximadamente **0,26**, em 85 municípios com dados em setembro de 2026. A associação linear positiva é fraca e não permite afirmar que a presença de agências cause aumento do crédito.

A Selic passou de 11,75% a.a. em janeiro de 2024 para 13,75% a.a. em setembro de 2026 na série mensal tratada. Sua evolução contextualiza o cenário econômico, sem estabelecer um efeito causal sobre os saldos.

## 10. Dashboard interativo

O aplicativo foi desenvolvido em Streamlit com Plotly, utilizando layout amplo, tema escuro, cartões de indicadores e formatação de valores em português.

- **Filtros globais:** período, território, região de planejamento e município; botão para limpar filtros.
- **Cinco KPIs:** carteira, crédito por habitante, agências, instituições e municípios com registro. Variação mensal quando aplicável.
- **Panorama do Crédito:** evolução mensal e média móvel, composição territorial, ranking municipal, densidade de agências e evolução da Selic.
- **Desenvolvimento Territorial:** carteiras regionais, rankings municipais, crescimento e comparação da participação no crédito com a participação na população.
- **Rede Bancária e Instituições:** rankings de agências e instituições, concentração e análise regional.
- **Evolução e Análise Econômica:** variações mensais e diagnóstico por correlação.
- **Dados e Metodologia:** tabela filtrada, exportação CSV e explicação dos indicadores.

A conexão ao SQLite utiliza `st.cache_resource`; a leitura e a preparação dos dados utilizam `st.cache_data`. As visualizações incluem linhas, barras, roscas e tabelas, acompanhadas de textos de interpretação.

## 11. Tecnologias e execução local

- Python 3.13, VS Code e Jupyter Notebook
- Pandas e Requests para coleta e tratamento
- SQLAlchemy, PostgreSQL (pgAdmin 4) e SQLite
- Streamlit e Plotly
- Git, GitHub e Streamlit Community Cloud

Para executar o aplicativo localmente no Windows (PowerShell):

```powershell
git clone https://github.com/evil-oliver/ceara-credit-analytics.git
cd ceara-credit-analytics
python -m venv .cred
.\.cred\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Se o ambiente virtual já existir, não é necessário criá-lo novamente. O arquivo `banco/ceara_credit.db` deve estar presente. O aplicativo pode ser executado sem instalar um servidor PostgreSQL.

A reprodução completa da coleta e dos notebooks requer também os arquivos de origem, a configuração do ambiente de desenvolvimento e, para o PostgreSQL, credenciais locais não versionadas. As dependências de desenvolvimento devem ser revisadas antes de garantir a reprodução integral dessa etapa.

## 12. Limitações e possibilidades futuras

- O indicador ESTBAN selecionado não mede novas liberações, contratos, inadimplência ou endividamento individual das famílias.
- Não há identificação direta das operações do programa Ceará Credi na base utilizada.
- Municípios sem registros bancários não devem ser classificados como municípios sem acesso ao crédito.
- Mudanças de cobertura e composição institucional podem afetar comparações temporais. A causa das variações expressivas exige investigação adicional.
- Estimativas populacionais fixas de 2025 não capturam a variação demográfica ao longo dos 33 meses.
- A correlação não controla outras variáveis econômicas e não comprova causalidade.

Possíveis evoluções: integração de indicadores de renda, PIB municipal e atividade econômica; investigação da cobertura institucional; correção monetária; séries complementares de concessões, inadimplência e microcrédito.

## 13. Desenvolvimento e uso de inteligência artificial

O projeto foi construído de forma incremental, com execução e validação dos resultados pela dupla no ambiente local. A inteligência artificial foi utilizada como apoio à aprendizagem, à organização da arquitetura, à revisão de código, ao tratamento de erros, às sugestões de visualização e à documentação.

As decisões metodológicas e as interpretações foram discutidas ao longo do desenvolvimento, incluindo o recorte temporal, a preservação dos valores ausentes, a diferenciação entre saldo e liberação de crédito e a escolha das visualizações.

A utilização da IA como apoio não substitui a conferência das fontes, a execução do código, a análise crítica dos resultados nem a responsabilidade pela apresentação do projeto.

---

Projeto acadêmico de análise de dados públicos — Digital College.
