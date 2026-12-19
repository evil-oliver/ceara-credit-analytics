"""Ceará Credit Analytics | Dashboard de crédito e desenvolvimento regional."""
from pathlib import Path
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sqlalchemy import create_engine, text

# 1. CONFIGURAÇÃO E IDENTIDADE VISUAL -------------------------------------------
st.set_page_config(page_title="Ceará Credit Analytics", page_icon="📊", layout="wide")
ROOT = Path(__file__).resolve().parent  # caminhos relativos à raiz do projeto
DB = ROOT / "banco" / "ceara_credit.db"
# Paleta noturna original: contraste alto para apresentação.
AZUL, TURQUESA, VERDE, LARANJA = "#E5EDF6", "#32C7B5", "#A8D87A", "#FFAE72"
CIANO, VIOLETA = "#61B7F0", "#A69BFA"
CINZA, CLARO = "#617487", "#344759"
CORES = {"Capital": VIOLETA, "Região Metropolitana": CIANO, "Interior": TURQUESA,
         "Fortaleza": VIOLETA, "RMF": CIANO}
st.markdown("""
<style>
/* Tema executivo: acompanha a configuração nativa em .streamlit/config.toml */
.stApp {background:#101B2B; color:#E5EDF6;}
[data-testid="stHeader"] {background:#101B2B;}
.block-container {padding-top:4rem; padding-bottom:2rem;
padding-left:clamp(1rem,2.1vw,2.2rem);padding-right:clamp(1rem,2.1vw,2.2rem);max-width:1680px;}
[data-testid="stSidebar"] {background:#182638;border-right:1px solid #304154;}
[data-testid="stMetric"] {background:#1B2B3D;border:1px solid #34485E;
border-top:3px solid #32C7B5;border-radius:12px;padding:14px 13px;
min-height:126px;box-shadow:0 3px 12px #07101C55;transition:transform .15s ease;}
[data-testid="stMetric"]:hover {transform:translateY(-2px);}
[data-testid="stMetricLabel"] p {font-size:.78rem;font-weight:600;letter-spacing:.35px;
text-transform:uppercase;color:#AEBFD1;white-space:normal;overflow-wrap:anywhere;}
[data-testid="stMetricValue"],[data-testid="stMetricValue"] > div {color:#F5F8FC;
font-size:clamp(1.1rem,1.7vw,1.8rem);font-weight:700;font-variant-numeric:tabular-nums;}
[data-testid="stMetricDelta"] {font-size:.82rem;}
[data-testid="stMetricDelta"] svg {color:#AEBFD1;}
[data-testid="stVerticalBlockBorderWrapper"],[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {
background:#1B2B3D;border-color:#34485E !important;border-radius:13px;}
/* O elemento com borda varia entre versões; a classe com :has mantém o isolamento dos cards. */
[data-testid="stVerticalBlock"] [data-testid="stVerticalBlockBorderWrapper"] {
box-shadow:0 3px 9px #07101C22;}
/* Títulos homogêneos e cards de mesma altura por linha. */
[data-testid="stHorizontalBlock"] {align-items:stretch;}
[data-testid="stHeading"] h3 {font-size:1.13rem !important;line-height:1.35 !important;}
[data-testid="stCaptionContainer"] p {font-size:.84rem;line-height:1.45;}
.stTabs [data-baseweb="tab-list"] {gap:8px;}
button[data-baseweb="tab"] {font-size:.91rem;font-weight:600;padding:.7rem .75rem;}
button[data-baseweb="tab"][aria-selected="true"] {color:#32C7B5;}
.stTabs [data-baseweb="tab-highlight"] {background:#32C7B5;}
.hero {background:linear-gradient(115deg,#1B3445,#17344A);
border:1px solid #344B60;border-left:4px solid #32C7B5;border-radius:12px;
padding:19px 24px;margin-bottom:13px;}
.hero h1 {color:#F5F8FC;margin:0;font-size:1.8rem;padding:0;line-height:1.25;}
.hero p {color:#B9D0DF;margin:6px 0 0;font-size:.95rem;}
[data-testid="stCaptionContainer"] {color:#B4C3D3;}
[data-testid="stSidebar"] button[kind="primary"] {background:#32C7B5;color:#10212B;}
footer {visibility:hidden;}
@media(max-width:768px){.block-container{padding-left:1rem;padding-right:1rem;}
.hero{padding:16px;}.hero h1{font-size:1.4rem;}}
@media(prefers-reduced-motion:reduce){[data-testid="stMetric"]:hover{transform:none;}}
</style>
<div class="hero"><h1>Ceará Credit Analytics</h1>
<p>Observatório de Crédito e Desenvolvimento Regional</p></div>
""", unsafe_allow_html=True)

# 2. CARGA DE DADOS -------------------------------------------------------------
@st.cache_resource
def conectar(caminho):
    return create_engine("sqlite:///" + caminho)

@st.cache_data(show_spinner=False)
def carregar(caminho, versao):
    with conectar(caminho).connect() as conn:
        df = pd.read_sql(text("SELECT * FROM base_analitica"), conn)
    df["codigo_ibge"] = df["codigo_ibge"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(7)
    df["ano_mes"] = df["ano_mes"].astype(str).str[:7]
    for c in ["populacao_2025", "saldo_credito", "qtd_agencias", "qtd_instituicoes", "taxa_selic"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df["com_registro"] = df["status_cobertura_estban"].eq("Com registro") & df["saldo_credito"].notna()
    return df.sort_values(["ano_mes", "municipio"])

@st.cache_data(show_spinner=False)
def carregar_instituicoes(caminho, versao):
    """Tabela ESTBAN tratada: uma observação por instituição, município e mês."""
    with conectar(caminho).connect() as conn:
        d = pd.read_sql(text("SELECT * FROM estban"), conn)
    d.columns = d.columns.str.strip().str.lower()
    aliases = {"nome_instituicao": "instituicao", "codmun_ibge": "codigo_ibge",
               "verbete_160_operacoes_de_credito": "saldo_credito"}
    for antiga,nova in aliases.items():
        if nova not in d.columns and antiga in d.columns:
            d=d.rename(columns={antiga:nova})
    if "ano_mes" not in d.columns and "data_base" in d.columns:
        dt=d["data_base"].astype(str).str.replace(r"\.0$", "", regex=True)
        d["ano_mes"]=dt.str[:4]+"-"+dt.str[4:6]
    obrigatorias={"codigo_ibge","ano_mes","cnpj","instituicao","saldo_credito"}
    if not obrigatorias.issubset(d.columns):
        raise ValueError("Colunas não localizadas: "+", ".join(sorted(obrigatorias-set(d.columns))))
    d["codigo_ibge"]=d["codigo_ibge"].astype(str).str.replace(r"\.0$", "", regex=True).str.zfill(7)
    dt=d["ano_mes"].astype(str).str.replace(r"\.0$", "",regex=True)
    d["ano_mes"]=dt.where(dt.str.contains("-"),dt.str[:4]+"-"+dt.str[4:6]).str[:7]
    d["cnpj"]=d["cnpj"].astype("string").str.replace(r"\.0$", "",regex=True).str.replace(r"[^0-9]","",regex=True).str.zfill(8)
    d["instituicao"]=d["instituicao"].astype("string").str.strip()
    d["saldo_credito"]=pd.to_numeric(d["saldo_credito"],errors="coerce")
    d=d.dropna(subset=["cnpj","instituicao","saldo_credito"])
    # Preservar o identificador do Banco do Brasil na ESTBAN
    banco_brasil = (
        d["cnpj"].eq("00000000")
        & d["instituicao"].str.upper().eq("BCO DO BRASIL S.A.")
    )

    d = d[
        (d["cnpj"].ne("00000000") | banco_brasil)
        & d["instituicao"].ne("")
    ]
    nomes=d.sort_values("ano_mes").drop_duplicates("cnpj",keep="last").set_index("cnpj")["instituicao"]
    d["instituicao"]=d["cnpj"].map(nomes)
    return d

if not DB.exists():
    # Permite outra nomenclatura do arquivo SQLite na pasta banco.
    candidatos = sorted((ROOT / "banco").glob("*.db")) + sorted((ROOT / "banco").glob("*.sqlite")) + sorted((ROOT / "banco").glob("*.sqlite3"))
    if len(candidatos) == 1:
        DB = candidatos[0]
    else:
        st.error("Banco SQLite não encontrado. Confira o arquivo .db na pasta banco do projeto.")
        st.stop()
try:
    df = carregar(str(DB), DB.stat().st_mtime_ns)
except Exception as exc:
    st.error(f"Não foi possível carregar a tabela base_analitica: {exc}")
    st.stop()
if df.empty or df.duplicated(["codigo_ibge", "ano_mes"]).any():
    st.error("A base está vazia ou tem chaves município/mês duplicadas.")
    st.stop()

# 3. FUNÇÕES DE ANÁLISE E FORMATAÇÃO --------------------------------------------
def num(v, dec=0):
    if pd.isna(v):
        return "Sem dados"
    return f"{v:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".")

def reais(v, curto=False):
    if pd.isna(v):
        return "Sem dados"
    if curto:
        for limite, sufixo in [(1e9," bi"), (1e6," mi"), (1e3," mil")]:
            if abs(v) >= limite:
                return f"R$ {num(v/limite, 2)}{sufixo}"
    return "R$ " + num(v, 2)

def mes_br(v):
    return f"{v[5:7]}/{v[:4]}"

def normalizar_intervalo(intervalo, meses):
    """Aceita intervalo de dois meses ou um único mês válido."""
    if isinstance(intervalo, (tuple, list)) and len(intervalo) == 2:
        if all(m in meses for m in intervalo):
            return tuple(sorted(intervalo))
    if isinstance(intervalo, str) and intervalo in meses:
        return intervalo, intervalo
    return meses[0], meses[-1]

def soma(s):
    return s.sum(min_count=1)

def resumo(d, chave=None):
    """Estoque do mês; população somada uma vez por município."""
    def calcular(g):
        reg = g["com_registro"]
        pop = soma(g["populacao_2025"])
        saldo = soma(g.loc[reg, "saldo_credito"])
        agencias = soma(g.loc[reg, "qtd_agencias"])
        return {"saldo": saldo, "pop": pop, "agencias": agencias,
                "municipios": g["codigo_ibge"].nunique(),
                "cobertos": g.loc[reg, "codigo_ibge"].nunique(),
                "pop_coberta": suma_pop(g, reg),
                "per_capita": saldo/pop if pd.notna(pop) and pop > 0 else float("nan"),
                "densidade": agencias * 10000/pop if pd.notna(pop) and pop > 0 else float("nan")}
    if chave is None:
        return calcular(d)
    lista = [{chave: k, **calcular(g)} for k,g in d.groupby(chave, sort=True)]
    return pd.DataFrame(lista)

def suma_pop(g, reg):
    return g.loc[reg, "populacao_2025"].sum()

def delta(a,b):
    if pd.isna(a) or pd.isna(b) or b == 0:
        return None
    return f"{(a/b-1)*100:+.1f}%".replace(".", ",")

def ranking_instituicoes(d, por_regiao=False):
    """Calcula o saldo médio dos meses com registro, sem somar estoques ao longo do tempo."""
    chaves=(["regiao_planejamento"] if por_regiao else [])+["cnpj","instituicao"]
    mensal_inst=(d.groupby(chaves+["ano_mes"],as_index=False)["saldo_credito"].sum(min_count=1))
    r=(mensal_inst.groupby(chaves,as_index=False)
       .agg(saldo=("saldo_credito","mean"),meses_com_dados=("saldo_credito","count")))
    if por_regiao:
        r=r.sort_values(["regiao_planejamento","saldo"],ascending=[True,False])
        r["posicao"]=r.groupby("regiao_planejamento").cumcount()+1
    else:
        r=r.sort_values("saldo",ascending=False)
        r["posicao"]=range(1,len(r)+1)
    return r

def unidade_monetaria(serie):
    """Escolhe uma unidade legível para os eixos sem alterar o valor do tooltip."""
    maior = serie.abs().max()
    if pd.isna(maior):
        return 1, "R$"
    for fator, rotulo in [(1e9,"R$ bilhões"),(1e6,"R$ milhões"),(1e3,"R$ mil")]:
        if maior >= fator:
            return fator, rotulo
    return 1, "R$"

def card(titulo, altura=None):
    """Contêineres de uma mesma linha usam a mesma altura; títulos compactos."""
    caixa=st.container(border=True,height=altura) if altura else st.container(border=True)
    with caixa:
        st.subheader(titulo)
    return caixa

def apresentar(fig, chave, altura=330, rosca=False, horizontal=False):
    margem=dict(l=12,r=22,t=28,b=55) if rosca else (
        dict(l=12,r=70,t=26,b=28) if horizontal else dict(l=72,r=22,t=36,b=55))
    fig.update_layout(height=altura,margin=margem,
        paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Arial, sans-serif",size=12,color=AZUL),
        separators=",.",legend=dict(orientation="h",x=0,y=1.07,yanchor="bottom",font=dict(size=11)),
        hoverlabel=dict(bgcolor="#17283A",font_color="#F5F8FC",bordercolor="#50657D"))
    if rosca:
        fig.update_layout(legend=dict(orientation="h",x=.5,xanchor="center",y=-.04,yanchor="top"))
    else:
        fig.update_xaxes(automargin=True,title_standoff=12,zeroline=False,showgrid=False)
        fig.update_yaxes(automargin=True,title_standoff=14,zeroline=False,
            showgrid=not horizontal,gridcolor="#344759")
    st.plotly_chart(fig,use_container_width=True,theme=None,
        config={"displaylogo":False,"scrollZoom":False},key=chave)

def barras(t,nome,valor,chave,formato="moeda",n=None,cores=None,altura=None):
    t=t.dropna(subset=[valor]).sort_values(valor,ascending=False)
    if n: t=t.head(n)
    if t.empty:
        st.info("Não há registros suficientes para este recorte.")
        return
    t=t.iloc[::-1]
    if formato=="moeda":
        labels=[reais(v,True) for v in t[valor]]
        full=[reais(v) for v in t[valor]]
    elif formato=="percentual":
        labels=[num(v,1)+"%" for v in t[valor]]
        full=labels
    elif formato=="decimal":
        labels=[num(v,2) for v in t[valor]]
        full=labels
    else:
        labels=[num(v) for v in t[valor]]
        full=labels
    cor=[cores.get(x,TURQUESA) for x in t[nome]] if cores else [
        TURQUESA if v>=0 else LARANJA for v in t[valor]]
    fig=go.Figure(go.Bar(x=t[valor],y=t[nome],orientation="h",marker_color=cor,
        text=labels,textposition="outside",textfont=dict(color=AZUL,size=12),
        cliponaxis=False,customdata=full,hovertemplate="%{y}<br>%{customdata}<extra></extra>"))
    maximo=max(t[valor].max(),0)
    minimo=min(t[valor].min(),0)
    amplitude=max(maximo-minimo,1)
    if nome=="instituicao":
        fig.update_yaxes(tickmode="array",tickvals=t[nome].tolist(),
            ticktext=[str(v)[:29]+"…" if len(str(v))>30 else str(v) for v in t[nome]])
    fig.update_xaxes(range=[minimo-amplitude*.16 if minimo<0 else 0,
                            maximo+amplitude*.33],showticklabels=False)
    apresentar(fig,chave,altura or max(270,32*len(t)+72),horizontal=True)

def rosca(labels,values,cores,centro,chave,monetario=False,altura=285):
    if any(pd.isna(v) or v<0 for v in values) or sum(values)<=0:
        st.info("Composição percentual não disponível neste recorte.")
        return
    fig=go.Figure(go.Pie(labels=labels,values=values,hole=.66,sort=False,
        marker=dict(colors=cores,line=dict(color="#1B2B3D",width=2)),
        textinfo="percent",textposition="inside",insidetextfont=dict(color="#FFFFFF",size=12),
        customdata=[reais(v) if monetario else num(v) for v in values],
        hovertemplate="%{label}<br>%{customdata}<br>%{percent}<extra></extra>"))
    fig.update_layout(annotations=[dict(text=centro,x=.5,y=.5,showarrow=False,
        font=dict(size=15,color=AZUL))])
    apresentar(fig,chave,altura,rosca=True)

def crescimento_municipal(base,inicio,fim):
    """Compara saldos observados nos dois meses; denominador deve ser positivo."""
    chaves=["codigo_ibge","municipio"]
    ini=base.loc[(base["ano_mes"]==inicio)&base["com_registro"],chaves+["saldo_credito"]]
    ult=base.loc[(base["ano_mes"]==fim)&base["com_registro"],chaves+["saldo_credito"]]
    g=ini.merge(ult,on=chaves,suffixes=("_inicio","_fim"),validate="one_to_one")
    g=g[g["saldo_credito_inicio"]>0].copy()
    g["crescimento"]=(g["saldo_credito_fim"]/g["saldo_credito_inicio"]-1)*100
    return g

# 4. FILTROS GLOBAIS ------------------------------------------------------------
meses = sorted(df["ano_mes"].unique())
TODOS = "Todos"
TODAS = "Todas"
def resetar():
    st.session_state.update(periodo_v31=(meses[0],meses[-1]),grupo=TODOS,regiao=TODAS,municipio=TODOS, modo_inst="Último mês do filtro", regiao_inst="Todas as regiões")
def grupo_mudou():
    st.session_state.update(regiao=TODAS,municipio=TODOS,regiao_inst="Todas as regiões")
def regiao_mudou():
    st.session_state["municipio"]=TODOS
    st.session_state["regiao_inst"]="Todas as regiões"

for k,v in {"grupo":TODOS,"regiao":TODAS,"municipio":TODOS}.items():
    if k not in st.session_state:
        st.session_state[k]=v
with st.sidebar:
    st.header("Filtros globais")
    st.caption("Escolha o território e o período da análise.")
    # O valor inicial deve ser uma tupla explícita para ativar o seletor de intervalo.
    # A chave nova evita reaproveitar o estado incompatível da versão anterior.
    if len(meses) == 1:
        inicio = fim = meses[0]
        st.caption("Período disponível: " + mes_br(inicio))
    else:
        intervalo = st.select_slider("Período", options=meses,
            value=(meses[0], meses[-1]), format_func=mes_br, key="periodo_v31")
        # Proteção adicional caso alguma versão do widget devolva um único mês.
        inicio, fim = normalizar_intervalo(intervalo, meses)
    grupo=st.selectbox("Território",[TODOS]+sorted(df["grupo_territorial"].dropna().unique()),
                       key="grupo",on_change=grupo_mudou)
    geo_df=df if grupo==TODOS else df[df["grupo_territorial"]==grupo]
    op_reg=[TODAS]+sorted(geo_df["regiao_planejamento"].dropna().unique())
    if st.session_state.regiao not in op_reg:
        st.session_state.regiao=TODAS
    regiao=st.selectbox("Região de planejamento",op_reg,key="regiao",on_change=regiao_mudou)
    if regiao!=TODAS:
        geo_df=geo_df[geo_df["regiao_planejamento"]==regiao]
    op_mun=[TODOS]+sorted(geo_df["municipio"].dropna().unique())
    if st.session_state.municipio not in op_mun:
        st.session_state.municipio=TODOS
    municipio=st.selectbox("Município",op_mun,key="municipio",help="Digite o nome para buscar.")
    if municipio!=TODOS:
        geo_df=geo_df[geo_df["municipio"]==municipio]
    st.button("Limpar filtros",on_click=resetar,use_container_width=True,type="primary")
    filtrado=geo_df[geo_df["ano_mes"].between(inicio,fim)].copy()
    st.download_button("Baixar dados filtrados (CSV)",filtrado.drop(columns="com_registro").to_csv(
        index=False,sep=";",decimal=",").encode("utf-8-sig"),"ceara_credito_filtrado.csv",
        "text/csv",use_container_width=True)
    st.divider()
    st.caption("Fontes: Banco Central do Brasil e IBGE. População de referência: estimativa de 2025.")

atual=filtrado[filtrado["ano_mes"]==fim]
if atual.empty:
    st.info("Nenhum dado no recorte selecionado.")
    st.stop()
mes_anterior=str(pd.Period(fim,freq="M")-1)
anterior=geo_df[geo_df["ano_mes"]==mes_anterior]
a,b=resumo(atual),resumo(anterior)
territorio=" › ".join(x for x in [grupo,regiao,municipio] if x not in (TODOS,TODAS)) or "Ceará — todos os municípios"

# Carrega a tabela por instituição uma única vez para o KPI e para os rankings.
erro_inst=None
try:
    inst=carregar_instituicoes(str(DB),DB.stat().st_mtime_ns)
    territorio_inst=geo_df[["codigo_ibge","regiao_planejamento"]].drop_duplicates("codigo_ibge")
    inst=inst.merge(territorio_inst,on="codigo_ibge",how="inner",validate="many_to_one")
    inst=inst[inst["ano_mes"].between(inicio,fim)].copy()
    inst_atual=inst[inst["ano_mes"]==fim]
    # Ausência de registro não permite afirmar que existem zero instituições.
    total_inst=inst_atual["cnpj"].nunique() if not inst_atual.empty else float("nan")
except Exception as exc:
    erro_inst=str(exc)
    total_inst=float("nan")
    inst=pd.DataFrame()
    inst_atual=pd.DataFrame()

st.caption(f"{territorio}  |  {mes_br(inicio)} a {mes_br(fim)}")
st.markdown(f"**Indicadores de referência · {mes_br(fim)}**")
c=st.columns(5)
c[0].metric("Carteira de crédito",reais(a["saldo"],True),delta(a["saldo"],b["saldo"]),
    help="Saldo de operações de crédito no mês, não novas liberações.",delta_color="off")
c[1].metric("Crédito por habitante",reais(a["per_capita"]),delta(a["per_capita"],b["per_capita"]),
    help="Saldo registrado/população estimada de todos os municípios do recorte.",delta_color="off")
c[2].metric("Agências informadas",num(a["agencias"]),delta(a["agencias"],b["agencias"]),
    help="Quantidade de agências informadas na ESTBAN.",delta_color="off")
c[3].metric("Instituições financeiras",num(total_inst),
    help="CNPJs distintos da tabela ESTBAN no mês, sem repetir instituições por município.")
c[4].metric("Municípios com registro",f'{a["cobertos"]}/{a["municipios"]}',
    help="Municípios com saldo informado no mês.")
st.caption(f"População estimada do recorte (2025): {num(a['pop'])} habitantes. "
           "Variações dos KPIs versus o mês anterior, quando disponíveis. Sem registro não significa sem crédito.")

t1,t2,ti,t3,t4=st.tabs(["Panorama do Crédito","Desenvolvimento Territorial",
    "Rede Bancária e Instituições","Evolução e Análise Econômica","Dados e Metodologia"])
rg=resumo(atual,"regiao_planejamento")
mun=resumo(atual,"municipio")
grp=resumo(atual,"grupo_territorial")
mensal=resumo(filtrado,"ano_mes").sort_values("ano_mes").reset_index(drop=True)
fator_saldo,rotulo_saldo=unidade_monetaria(mensal["saldo"])
hover_saldo=[[reais(v),f"{c}/{m}"] for v,c,m in zip(mensal["saldo"],mensal["cobertos"],mensal["municipios"])]

# 5. PANORAMA ----------------------------------------------------------------
with t1:
    e,d=st.columns([1.65,1])
    with e:
        with card("Evolução mensal da carteira de crédito",465):
            fig=go.Figure(go.Scatter(x=pd.to_datetime(mensal["ano_mes"]),
                y=mensal["saldo"]/fator_saldo,mode="lines+markers",name="Saldo registrado",
                line=dict(color=TURQUESA,width=3),fill="tozeroy",fillcolor="rgba(50,199,181,.13)",
                marker=dict(size=5),customdata=hover_saldo,connectgaps=False,
                hovertemplate="%{x|%m/%Y}<br>Saldo: %{customdata[0]}<br>Municípios: %{customdata[1]}<extra></extra>"))
            media=mensal["saldo"].rolling(3,min_periods=3).mean()
            if media.notna().any():
                fig.add_trace(go.Scatter(x=pd.to_datetime(mensal["ano_mes"]),y=media/fator_saldo,
                    name="Média móvel (3 meses)",mode="lines",line=dict(color=CIANO,dash="dash",width=2),
                    customdata=[reais(v) for v in media],hovertemplate="%{x|%m/%Y}<br>%{customdata}<extra></extra>"))
            fig.update_yaxes(title=f"Saldo ({rotulo_saldo})",tickformat=",.2~f")
            fig.update_xaxes(tickformat="%m/%Y")
            apresentar(fig,"evolucao",335)
            dif=delta(mensal.iloc[-1]["saldo"],mensal.iloc[0]["saldo"])
            st.caption(f"Saldo inicial: {reais(mensal.iloc[0]['saldo'],True)} • final: {reais(a['saldo'],True)}"
                       +(f" • variação: {dif}." if dif else "."))
    with d:
        with card("Carteira por território",465):
            barras(grp,"grupo_territorial","saldo","grupos",cores=CORES,altura=335)
            g=grp.dropna(subset=["saldo"])
            if not g.empty:
                r=g.loc[g["saldo"].idxmax()]
                st.caption(f"Maior saldo registrado: {r['grupo_territorial']} — {reais(r['saldo'],True)}.")

    e,d=st.columns([1,1.65])
    with e:
        with card("Composição territorial da carteira",430):
            g=grp.dropna(subset=["saldo"])
            if not g.empty:
                rosca(g["grupo_territorial"].tolist(),g["saldo"].tolist(),
                    [CORES.get(k,TURQUESA) for k in g["grupo_territorial"]],
                    reais(soma(g["saldo"]),True),"rosca_credito",True,300)
                st.caption("Participação no saldo informado no mês final, dentro dos filtros.")
            else:
                st.info("Sem saldo registrado.")
    with d:
        with card("Top 5 municípios em carteira de crédito",430):
            top=mun.dropna(subset=["saldo"]).nlargest(5,"saldo")
            linhas=[]
            for _,r in top.iterrows():
                nome=r["municipio"]
                h=filtrado[filtrado["municipio"]==nome].sort_values("ano_mes")
                serie=[float(v)/1e6 if pd.notna(v) and ok else None
                       for v,ok in zip(h["saldo_credito"],h["com_registro"])]
                ant=anterior.loc[(anterior["municipio"]==nome)&anterior["com_registro"],"saldo_credito"]
                linhas.append({"Município":nome,"Carteira":reais(r["saldo"],True),
                    "Variação mensal":delta(r["saldo"],soma(ant)) or "—","Tendência":serie})
            if linhas:
                destaques=pd.DataFrame(linhas)
                if hasattr(st,"column_config") and hasattr(st.column_config,"LineChartColumn"):
                    st.dataframe(destaques,hide_index=True,use_container_width=True,
                        column_config={"Tendência":st.column_config.LineChartColumn("Tendência",
                        help="Saldo mensal em R$ milhões. Escala por linha; lacuna = sem registro.")})
                else:
                    st.dataframe(destaques.drop(columns="Tendência"),hide_index=True,use_container_width=True)
                st.caption("A variação compara o mês final com o mês imediatamente anterior.")
            else:
                st.info("Sem saldos informados.")

    e,d=st.columns(2)
    with e:
        with card("Top 10 em presença de agências",535):
            barras(mun,"municipio","densidade","rank_densidade",formato="decimal",n=10,altura=385)
            st.caption("Agências por 10 mil habitantes, no mês final; permite comparar cidades de tamanhos diferentes.")
    with d:
        with card("Evolução da taxa Selic",535):
            selic_mes=filtrado.groupby("ano_mes")["taxa_selic"].first().reindex(mensal["ano_mes"])
            fig=go.Figure(go.Scatter(x=pd.to_datetime(mensal["ano_mes"]),y=selic_mes.to_numpy(),
                mode="lines+markers",line=dict(color=LARANJA,width=3),marker=dict(size=5),
                customdata=[num(v,2)+"%" for v in selic_mes],
                hovertemplate="%{x|%m/%Y}<br>Selic: %{customdata}<extra></extra>",connectgaps=False))
            fig.update_yaxes(title="Selic (% a.a.)",ticksuffix="%",tickformat=".1f")
            fig.update_xaxes(tickformat="%m/%Y")
            apresentar(fig,"selic_contexto",385)
            st.caption(f"Selic inicial: {num(selic_mes.iloc[0],2)}% a.a. • final: {num(selic_mes.iloc[-1],2)}% a.a. Contexto nacional; não prova causalidade.")

# 6. DESENVOLVIMENTO TERRITORIAL ----------------------------------------------
with t2:
    with card("Carteira de crédito por região de planejamento"):
        barras(rg,"regiao_planejamento","saldo","rank_regioes")
        r=rg.dropna(subset=["saldo"])
        if not r.empty:
            l=r.loc[r["saldo"].idxmax()]
            st.caption(f"Maior carteira: {l['regiao_planejamento']} — {reais(l['saldo'],True)} em {mes_br(fim)}.")
    e,d=st.columns(2)
    with e:
        with card("Top 10 municípios por carteira",535):
            barras(mun,"municipio","saldo","rank_mun",n=10,altura=385)
            st.caption("Saldo de crédito registrado no mês de referência.")
    with d:
        with card("Top 10 maiores variações no período",535):
            if inicio==fim:
                st.info("Selecione pelo menos dois meses para comparar o crescimento.")
            else:
                crescimento=crescimento_municipal(filtrado,inicio,fim)
                barras(crescimento,"municipio","crescimento","rank_crescimento",formato="percentual",n=10,altura=385)
                st.caption(f"Variação de {mes_br(inicio)} a {mes_br(fim)}; municípios com registro nos dois meses e saldo inicial positivo.")
    with card("Crédito por habitante nas regiões"):
        barras(rg,"regiao_planejamento","per_capita","rank_pc")
        st.caption("Saldo registrado dividido pela população estimada de todos os municípios da região no recorte.")
    with card("Participação no crédito versus população"):
        g=grp.copy()
        total=soma(g["saldo"])
        g["pct_credito"]=g["saldo"]/total*100 if pd.notna(total) and total>0 else float("nan")
        g["pct_pop"]=g["pop"]/g["pop"].sum()*100
        fig=go.Figure()
        for col,label,cor in [("pct_credito","Participação no crédito",TURQUESA),
                              ("pct_pop","Participação na população",CIANO)]:
            fig.add_bar(x=g["grupo_territorial"],y=g[col],name=label,marker_color=cor,
                text=[num(v,1)+"%" if pd.notna(v) else "" for v in g[col]],textposition="outside",
                customdata=[num(v,2)+"%" for v in g[col]],hovertemplate="%{x}<br>%{customdata}<extra></extra>")
        fig.update_layout(barmode="group")
        fig.update_yaxes(ticksuffix="%",range=[0,120])
        apresentar(fig,"participacoes",350)
        if g["pct_credito"].notna().any():
            g["dif"]=g["pct_credito"]-g["pct_pop"]
            r=g.loc[g["dif"].idxmax()]
            st.caption(f"{r['grupo_territorial']}: {num(r['pct_credito'],1)}% do saldo registrado e {num(r['pct_pop'],1)}% da população do recorte. A comparação não comprova acesso individual ao crédito.")

# 7. REDE BANCÁRIA -----------------------------------------------------------
with ti:
    e,d=st.columns([1,1])
    with e:
        with card("Top 10 municípios por quantidade de agências",535):
            barras(mun,"municipio","agencias","rank_agencias",formato="inteiro",n=10,altura=385)
            st.caption(f"Agências informadas em {mes_br(fim)}, não quantidade de instituições.")
    with d:
        with card("Instituições presentes em mais municípios",535):
            if erro_inst:
                st.warning("Tabela institucional indisponível: "+erro_inst)
            elif inst_atual.empty:
                st.info("Sem registros institucionais no mês.")
            else:
                pres=(inst_atual.groupby(["cnpj","instituicao"],as_index=False)
                      .agg(municipios=("codigo_ibge","nunique")))
                barras(pres,"instituicao","municipios","rank_presenca",formato="inteiro",n=5,altura=385)
                st.caption("Top 5 por quantidade de municípios com saldo informado no mês final.")
    with card("Agências bancárias por região de planejamento"):
        barras(rg,"regiao_planejamento","agencias","rank_agencias_reg",formato="inteiro")
        st.caption("Quantidade de agências informadas na data de referência.")
    if erro_inst:
        st.warning("Rankings de instituições indisponíveis: confira a tabela estban. "+erro_inst)
    elif inst.empty:
        st.info("Sem saldo institucional registrado no recorte.")
    else:
        st.markdown("**Referência dos rankings de instituições**")
        modo=st.radio("Referência",["Último mês do filtro","Saldo médio mensal no período"],
            horizontal=True,key="modo_inst",label_visibility="collapsed")
        rec=inst_atual if modo=="Último mês do filtro" else inst
        if rec.empty:
            st.info("Sem registros institucionais no mês selecionado.")
        else:
            ri=ranking_instituicoes(rec)
            e,d=st.columns([1.35,1])
            with e:
                with card("Top 5 instituições por carteira",460):
                    barras(ri,"instituicao","saldo","rank_instituicoes",n=5,altura=315)
                    st.caption("Saldo médio considera somente meses em que a instituição tem registro; não é soma de liberações.")
            with d:
                with card("Concentração nas cinco maiores instituições",460):
                    # Participação usa o último mês para manter a mesma referência para todas.
                    if inst_atual.empty:
                        st.info("Sem dados no mês final.")
                    else:
                        rr=ranking_instituicoes(inst_atual)
                        total=soma(rr["saldo"])
                        top=soma(rr.head(5)["saldo"])
                        if pd.notna(total) and total>0 and (rr["saldo"]>=0).all():
                            perc=top/total*100
                            rosca(["Cinco maiores","Demais"],[top,total-top],[TURQUESA,CINZA],
                                  num(perc,1)+"%","rosca_concentracao",True,290)
                            st.caption(f"Participação no saldo institucional de {mes_br(fim)}, independentemente da opção de média.")
                        else:
                            st.info("Composição percentual não disponível.")
            with card("Top 5 instituições por região selecionada"):
                regioes=["Todas as regiões"]+sorted(rec["regiao_planejamento"].dropna().unique())
                if st.session_state.get("regiao_inst") not in regioes:
                    st.session_state["regiao_inst"]="Todas as regiões"
                selecionada=st.selectbox("Região para o ranking",regioes,key="regiao_inst")
                rr=ranking_instituicoes(rec,por_regiao=True)
                rr=rr[rr["posicao"]<=5].copy()
                if selecionada!="Todas as regiões":
                    rr=rr[rr["regiao_planejamento"]==selecionada]
                    barras(rr,"instituicao","saldo","rank_inst_reg",n=5)
                tab=rr[["regiao_planejamento","posicao","instituicao","saldo","meses_com_dados"]].copy()
                tab["saldo"]=tab["saldo"].map(reais)
                st.dataframe(tab.rename(columns={"regiao_planejamento":"Região","posicao":"Posição",
                    "instituicao":"Instituição","saldo":"Saldo (R$)","meses_com_dados":"Meses com registro"}),
                    hide_index=True,use_container_width=True)
                st.caption("Ranking independente por região; a região respeita os filtros globais.")

# 8. EVOLUÇÃO ECONÔMICA -------------------------------------------------------
with t3:
    with card("Crescimento e retração mensal da carteira"):
        # Variação somente entre pares de meses observados, não preenche lacunas.
        v=mensal.copy()
        prev=v["saldo"].shift(1)
        v["variacao"]=((v["saldo"]/prev)-1)*100
        v.loc[prev.isna()|prev.le(0),"variacao"]=float("nan")
        v=v.dropna(subset=["variacao"])
        if v.empty:
            st.info("São necessários dois meses consecutivos com saldo informado e saldo anterior positivo.")
        else:
            fig=go.Figure(go.Bar(x=pd.to_datetime(v["ano_mes"]),y=v["variacao"],
                marker_color=[TURQUESA if x>=0 else LARANJA for x in v["variacao"]],
                text=[num(x,1)+"%" for x in v["variacao"]],textposition="outside",
                cliponaxis=False,customdata=[num(x,2)+"%" for x in v["variacao"]],
                hovertemplate="%{x|%m/%Y}<br>%{customdata}<extra></extra>"))
            fig.update_xaxes(tickformat="%m/%Y")
            fig.update_yaxes(title="Variação mensal (%)",ticksuffix="%")
            apresentar(fig,"variacao_mensal",400)
            maior=v.loc[v["variacao"].idxmax()]
            menor=v.loc[v["variacao"].idxmin()]
            st.caption(f"Maior variação: {num(maior['variacao'],1)}% ({mes_br(maior['ano_mes'])}) • menor: {num(menor['variacao'],1)}% ({mes_br(menor['ano_mes'])}).")
            st.caption("Mudanças de cobertura ou composição de instituições podem afetar o saldo; a variação não mede desembolsos nem prova causalidade.")
    with card("Diagnóstico e interpretação"):
        x=mun.dropna(subset=["densidade","per_capita"])
        corr=x["densidade"].corr(x["per_capita"]) if len(x)>2 and x["densidade"].nunique()>1 and x["per_capita"].nunique()>1 else float("nan")
        if pd.notna(corr):
            intensidade="fraca" if abs(corr)<.4 else "moderada" if abs(corr)<.7 else "forte"
            st.markdown(f"**Presença bancária e carteira por habitante:** correlação de Pearson de **{num(corr,2)}**, associação {intensidade} em {len(x)} municípios com dados.")
        else:
            st.caption("Amostra ou variabilidade insuficiente para calcular a correlação municipal.")
        st.caption("O indicador não demonstra causalidade. Selic e presença de agências são referências de contexto; outros fatores econômicos e mudanças de cobertura exigem investigação.")
with t4:
    st.subheader("Base de dados filtrada")
    st.caption(f"{len(filtrado):,} linhas no recorte.".replace(",",".")+" Cada linha corresponde a um município em um mês.")
    tabela=filtrado.drop(columns="com_registro").rename(columns={
        "codigo_ibge":"Código IBGE","municipio":"Município","populacao_2025":"População 2025",
        "grupo_territorial":"Território","regiao_planejamento":"Região de planejamento",
        "ano":"Ano","mes":"Mês","ano_mes":"Referência","taxa_selic":"Selic (% a.a.)",
        "saldo_credito":"Saldo de crédito (R$)","qtd_agencias":"Agências informadas",
        "qtd_instituicoes":"Instituições informadas","status_cobertura_estban":"Cobertura bancária",
        "credito_per_capita":"Crédito por habitante (R$)","agencias_10_mil_hab":"Agências por 10 mil hab."})
    st.dataframe(tabela,use_container_width=True,hide_index=True)
    st.download_button("Exportar tabela em CSV",filtrado.drop(columns="com_registro").to_csv(
        index=False,sep=";",decimal=",").encode("utf-8-sig"),"ceara_credito_filtrado.csv",
        "text/csv",key="download_tabela")
    with st.container(border=True):
        st.subheader("Como interpretar os indicadores")
        st.markdown("""
- **Saldo de crédito:** estoque de operações de crédito informado no mês pelas instituições na base de estatísticas bancárias municipais (ESTBAN), do Banco Central. Não equivale a crédito concedido no mês, ao número de contratos, nem ao endividamento individual das famílias. O indicador utilizado agrega operações sem distinguir pessoa física de pessoa jurídica.
- **Crédito por habitante:** saldo registrado dividido pela população estimada de todos os municípios do recorte. Não representa dívida média de cada pessoa.
- **Cobertura bancária:** município com saldo informado no mês. Células ausentes são preservadas como ausentes, não substituídas por zero. A localização do registro bancário não é necessariamente a residência do tomador.
- **Agências por 10 mil habitantes:** quantidade de agências informadas, dividida pela população e multiplicada por 10.000. Não inclui necessariamente canais digitais ou outros pontos de atendimento.
- **Selic:** taxa nacional de referência para contextualizar a evolução temporal.
- **Instituições financeiras:** classificação pelo CNPJ identificado na base ESTBAN. O ranking utiliza o saldo do mês final ou a média de saldos mensais com registros, nunca a soma de estoques no tempo.
- **Crescimento da carteira:** variação percentual entre saldos informados, com saldo anterior positivo. Exclui comparações sem dados.
- **Média móvel:** média dos três últimos saldos mensais observados (quando os três estão disponíveis). Não representa previsão, meta ou novas concessões.
- **População:** estimativas do IBGE para 2025, mantidas constantes em todo o período para fins de comparação.
""")
        st.markdown("**Fontes e recorte:** Banco Central do Brasil (ESTBAN e Selic), IBGE (SIDRA, tabela 6579) e classificação regional adotada no projeto.")
        st.caption(f"Base integral: {df['codigo_ibge'].nunique()} municípios • {df['regiao_planejamento'].nunique()} regiões • {len(meses)} meses ({mes_br(meses[0])} a {mes_br(meses[-1])}).")
        st.markdown("[Banco Central do Brasil](https://www.bcb.gov.br/) · [SIDRA/IBGE](https://sidra.ibge.gov.br/tabela/6579)")
