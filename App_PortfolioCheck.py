# ================================================================
#  PortfolioCheck — Evaluador de Portafolio de Inversión
#  Seminario de Especialización en Finanzas · UP 2026
#
#  Cálculos:
#    · Retorno individual y total del portafolio
#    · Peso (%) de cada activo
#    · Riesgo (volatilidad histórica anualizada)
#    · Sharpe Ratio simplificado
#    · Correlación entre activos (diversificación)
#    · Ganancia/Pérdida en USD
#
#  API: yfinance   |   Gráficos: plotly   |   UI: streamlit
# ================================================================

import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np

# ── Config ──────────────────────────────────────────────────
st.set_page_config(
    page_title="PortfolioCheck",
    page_icon="💼",
    layout="wide"
)

# ── CSS ─────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { background-color: #0a0f1e; }

    .hero {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
        border-radius: 20px; padding: 32px 40px; margin-bottom: 28px;
        border: 1px solid #0f3460;
    }
    .hero-title {
        font-size: 48px; font-weight: 900; margin: 0;
        background: linear-gradient(90deg, #e94560, #f5a623, #00d4aa);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        letter-spacing: 2px;
    }
    .hero-sub { color: #8892b0; font-size: 15px; margin-top: 8px; }

    .kpi {
        background: linear-gradient(145deg, #112240, #1d2d44);
        border: 1px solid #233554; border-radius: 16px;
        padding: 20px 16px; text-align: center;
        transition: transform 0.2s;
    }
    .kpi:hover { transform: translateY(-3px); }
    .kpi-icon  { font-size: 28px; }
    .kpi-label { color: #8892b0; font-size: 11px; text-transform: uppercase;
                 letter-spacing: 1.5px; margin: 6px 0 4px 0; }
    .kpi-val   { font-size: 28px; font-weight: 900; color: #ccd6f6; }
    .kpi-sub   { font-size: 12px; color: #8892b0; margin-top: 2px; }
    .pos { color: #64ffda !important; }
    .neg { color: #e94560 !important; }
    .neu { color: #f5a623 !important; }

    .sec {
        font-size: 18px; font-weight: 800; color: #64ffda;
        border-left: 4px solid #64ffda; padding-left: 12px;
        margin: 30px 0 16px 0;
    }

    .ticker-card {
        background: #112240; border: 1px solid #233554;
        border-radius: 12px; padding: 16px; margin-bottom: 10px;
    }
    .ticker-name { color: #ccd6f6; font-weight: 700; font-size: 16px; }
    .ticker-meta { color: #8892b0; font-size: 12px; }

    .insight-box {
        background: #0d1b2a; border-left: 3px solid #64ffda;
        border-radius: 8px; padding: 14px 18px; margin: 8px 0;
        color: #a8b2d8; font-size: 14px; line-height: 1.6;
    }
    .insight-box b { color: #64ffda; }

    .warn-box {
        background: #1a0a00; border-left: 3px solid #f5a623;
        border-radius: 8px; padding: 14px 18px; margin: 8px 0;
        color: #a8b2d8; font-size: 14px;
    }
    .warn-box b { color: #f5a623; }

    .danger-box {
        background: #1a0008; border-left: 3px solid #e94560;
        border-radius: 8px; padding: 14px 18px; margin: 8px 0;
        color: #a8b2d8; font-size: 14px;
    }
    .danger-box b { color: #e94560; }
</style>
""", unsafe_allow_html=True)

# ── HERO ────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <p class="hero-title">💼 PortfolioCheck</p>
  <p class="hero-sub">
    Evaluador inteligente de portafolios de inversión · 
    Universidad Panamericana · Seminario de Especialización en Finanzas 2026
  </p>
</div>
""", unsafe_allow_html=True)

# ── SIDEBAR — Parámetros iterables ──────────────────────────
with st.sidebar:
    st.markdown("## ⚙️ Configura tu Portafolio")
    st.markdown("---")

    st.markdown("### 📋 Activos")
    st.caption("Ingresa el ticker y cuánto invertiste en cada acción (USD)")

    # Portafolio predeterminado
    default_tickers  = ["AAPL", "MSFT", "TSLA", "AMZN", "NVDA"]
    default_montos   = [20000,  25000,  10000,  15000,  30000 ]

    n_activos = st.slider("Número de activos", 2, 8, 5)

    tickers_input = []
    montos_input  = []

    for i in range(n_activos):
        col1, col2 = st.columns([1, 1])
        with col1:
            t = st.text_input(
                f"Ticker {i+1}",
                value=default_tickers[i] if i < len(default_tickers) else "",
                key=f"tick_{i}"
            ).upper().strip()
        with col2:
            m = st.number_input(
                f"USD {i+1}",
                min_value=100, value=default_montos[i] if i < len(default_montos) else 5000,
                step=500, key=f"monto_{i}"
            )
        if t:
            tickers_input.append(t)
            montos_input.append(m)

    st.markdown("---")
    st.markdown("### 📅 Periodo de análisis")
    periodo = st.selectbox("Historial de precios",
        ["3mo", "6mo", "1y", "2y", "3y"], index=2,
        format_func=lambda x: {
            "3mo":"3 meses","6mo":"6 meses",
            "1y":"1 año","2y":"2 años","3y":"3 años"
        }[x]
    )

    tasa_rf = st.slider("📌 Tasa libre de riesgo (%)", 0.0, 10.0, 4.5, 0.5) / 100

    st.markdown("---")
    analizar = st.button("🔍 Analizar Portafolio", use_container_width=True, type="primary")

if not analizar:
    st.markdown("""
    <div class="insight-box">
    <b>¿Cómo usar PortfolioCheck?</b><br><br>
    1. En el panel izquierdo, escribe el <b>ticker</b> de cada acción
       (ej: AAPL = Apple, TSLA = Tesla, AMZN = Amazon)<br>
    2. Ingresa <b>cuánto dinero</b> tienes invertido en cada una (en USD)<br>
    3. Selecciona el <b>periodo</b> de análisis histórico<br>
    4. Presiona <b>Analizar Portafolio</b> y obtén tu diagnóstico completo
    </div>
    <div class="warn-box">
    <b>Tickers de ejemplo:</b> AAPL (Apple) · MSFT (Microsoft) · 
    TSLA (Tesla) · AMZN (Amazon) · NVDA (NVIDIA) · 
    GOOGL (Google) · META (Meta) · JPM (JPMorgan)
    </div>
    """, unsafe_allow_html=True)
    st.stop()

# ── CARGA DE DATOS ───────────────────────────────────────────
if len(tickers_input) < 2:
    st.error("❌ Necesitas al menos 2 tickers válidos.")
    st.stop()

with st.spinner("📡 Conectando con Yahoo Finance..."):
    try:
        raw = yf.download(
            tickers_input, period=periodo,
            progress=False, auto_adjust=True
        )
        if isinstance(raw.columns, pd.MultiIndex):
            precios = raw["Close"]
        else:
            precios = raw[["Close"]]
            precios.columns = tickers_input

        precios = precios.dropna(how="all").ffill().bfill()
        tickers_ok = [t for t in tickers_input if t in precios.columns
                      and precios[t].notna().sum() > 10]

        if len(tickers_ok) < 2:
            st.error("❌ No se pudieron obtener datos suficientes. Verifica los tickers.")
            st.stop()

        # Alinear montos con tickers válidos
        monto_map = dict(zip(tickers_input, montos_input))
        montos_ok = [monto_map[t] for t in tickers_ok]
        precios   = precios[tickers_ok]

    except Exception as e:
        st.error(f"❌ Error al descargar datos: {e}")
        st.stop()

# ── CÁLCULOS FINANCIEROS ─────────────────────────────────────

n   = len(tickers_ok)
total_invertido = sum(montos_ok)
pesos = np.array([m / total_invertido for m in montos_ok])

# Retornos diarios
retornos = precios.pct_change().dropna()

# Precio inicial y final para cada activo
precio_inicial = precios.iloc[0]
precio_final   = precios.iloc[-1]

# Retorno de cada activo en el periodo
retorno_activo = (precio_final - precio_inicial) / precio_inicial

# Ganancia/pérdida en USD por activo
ganancia_usd = [m * retorno_activo[t] for t, m in zip(tickers_ok, montos_ok)]

# Valor actual de cada posición
valor_actual = [m * (1 + retorno_activo[t]) for t, m in zip(tickers_ok, montos_ok)]

# Valor total actual
total_actual = sum(valor_actual)
ganancia_total = total_actual - total_invertido
retorno_total  = ganancia_total / total_invertido

# Volatilidad anualizada por activo
vol_activo = retornos.std() * np.sqrt(252)

# Volatilidad del portafolio (con correlaciones)
cov_matrix  = retornos.cov() * 252
corr_matrix = retornos.corr()
vol_portfolio = np.sqrt(pesos @ cov_matrix.values @ pesos)

# Retorno anualizado del portafolio
dias = len(retornos)
retorno_anual_portfolio = (1 + retorno_total) ** (252 / dias) - 1

# Sharpe Ratio del portafolio
sharpe = (retorno_anual_portfolio - tasa_rf) / vol_portfolio if vol_portfolio > 0 else 0

# Retorno histórico diario del portafolio
ret_portfolio_diario = retornos[tickers_ok] @ pesos

# Índice de diversificación (promedio de correlaciones — menor es mejor)
corr_vals = corr_matrix.values
upper_tri  = corr_vals[np.triu_indices_from(corr_vals, k=1)]
diversificacion = 1 - upper_tri.mean()   # 0=mal diversificado, 1=perfecto

# Diagnóstico automático
def diagnostico_retorno(r):
    if r > 0.15:   return ("Excelente 🚀", "pos")
    elif r > 0.05: return ("Bueno ✅",     "pos")
    elif r > 0:    return ("Positivo 📈",  "neu")
    elif r > -0.1: return ("Negativo 📉",  "neg")
    else:          return ("Crítico 🔴",   "neg")

def diagnostico_sharpe(s):
    if s > 2:    return ("Excepcional", "pos")
    elif s > 1:  return ("Bueno",       "pos")
    elif s > 0:  return ("Regular",     "neu")
    else:        return ("Negativo",    "neg")

def diagnostico_div(d):
    if d > 0.7:   return ("Bien diversificado 🌐",    "pos")
    elif d > 0.4: return ("Diversificación media ⚠️", "neu")
    else:         return ("Concentrado 🔴",           "neg")

ret_label, ret_cls     = diagnostico_retorno(retorno_total)
sharpe_label, sh_cls   = diagnostico_sharpe(sharpe)
div_label, div_cls     = diagnostico_div(diversificacion)

# ── KPIs ─────────────────────────────────────────────────────
st.markdown('<p class="sec">📊 Resumen del Portafolio</p>', unsafe_allow_html=True)

k1,k2,k3,k4,k5 = st.columns(5)

with k1:
    st.markdown(f"""<div class="kpi">
        <div class="kpi-icon">💰</div>
        <div class="kpi-label">Invertido</div>
        <div class="kpi-val">${total_invertido:,.0f}</div>
        <div class="kpi-sub">{n} activos</div>
    </div>""", unsafe_allow_html=True)

with k2:
    cls = "pos" if ganancia_total >= 0 else "neg"
    sig = "+" if ganancia_total >= 0 else ""
    st.markdown(f"""<div class="kpi">
        <div class="kpi-icon">{'📈' if ganancia_total>=0 else '📉'}</div>
        <div class="kpi-label">Ganancia / Pérdida</div>
        <div class="kpi-val {cls}">{sig}${ganancia_total:,.0f}</div>
        <div class="kpi-sub {cls}">{sig}{retorno_total*100:.1f}% en el periodo</div>
    </div>""", unsafe_allow_html=True)

with k3:
    st.markdown(f"""<div class="kpi">
        <div class="kpi-icon">📅</div>
        <div class="kpi-label">Ret. Anualizado</div>
        <div class="kpi-val {ret_cls}">{retorno_anual_portfolio*100:+.1f}%</div>
        <div class="kpi-sub">{ret_label}</div>
    </div>""", unsafe_allow_html=True)

with k4:
    st.markdown(f"""<div class="kpi">
        <div class="kpi-icon">⚡</div>
        <div class="kpi-label">Sharpe Ratio</div>
        <div class="kpi-val {sh_cls}">{sharpe:.2f}</div>
        <div class="kpi-sub">{sharpe_label}</div>
    </div>""", unsafe_allow_html=True)

with k5:
    st.markdown(f"""<div class="kpi">
        <div class="kpi-icon">🌐</div>
        <div class="kpi-label">Diversificación</div>
        <div class="kpi-val {div_cls}">{diversificacion*100:.0f}%</div>
        <div class="kpi-sub">{div_label}</div>
    </div>""", unsafe_allow_html=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── FILA 1: Composición + Rendimiento por activo ─────────────
st.markdown('<p class="sec">🧩 Composición y Rendimiento</p>', unsafe_allow_html=True)
col_pie, col_bar = st.columns([1, 2])

with col_pie:
    colores_pie = ["#64ffda","#e94560","#f5a623","#3b82f6","#8b5cf6","#10b981","#f43f5e","#06b6d4"]
    fig_pie = go.Figure(go.Pie(
        labels=tickers_ok,
        values=montos_ok,
        hole=0.6,
        marker=dict(colors=colores_pie[:n], line=dict(color="#0a0f1e", width=2)),
        textinfo="label+percent",
        textfont=dict(size=13, color="white"),
        hovertemplate="<b>%{label}</b><br>Invertido: $%{value:,.0f}<br>Peso: %{percent}<extra></extra>"
    ))
    fig_pie.add_annotation(
        text=f"${total_invertido:,.0f}",
        x=0.5, y=0.5, showarrow=False,
        font=dict(size=15, color="#64ffda", family="Arial Black")
    )
    fig_pie.update_layout(
        height=320, paper_bgcolor="#0a0f1e",
        margin=dict(l=0,r=0,t=10,b=0),
        showlegend=False
    )
    st.plotly_chart(fig_pie, use_container_width=True)

with col_bar:
    fig_bar = go.Figure()

    colores_bar = ["#64ffda" if r >= 0 else "#e94560" for r in retorno_activo[tickers_ok]]

    fig_bar.add_trace(go.Bar(
        x=tickers_ok,
        y=[retorno_activo[t]*100 for t in tickers_ok],
        marker=dict(color=colores_bar, line=dict(color="#0a0f1e", width=1)),
        text=[f"{retorno_activo[t]*100:+.1f}%" for t in tickers_ok],
        textposition="outside",
        textfont=dict(color="white", size=13),
        hovertemplate="<b>%{x}</b><br>Retorno: %{y:.1f}%<extra></extra>",
        name="Retorno %"
    ))

    fig_bar.add_hline(y=0, line_color="#8892b0", line_dash="dot", opacity=0.5)

    fig_bar.update_layout(
        height=320, paper_bgcolor="#0a0f1e", plot_bgcolor="#0a0f1e",
        font=dict(color="#8892b0"),
        margin=dict(l=10,r=10,t=20,b=10),
        yaxis=dict(title="Retorno en el periodo (%)", gridcolor="#112240", zeroline=False),
        xaxis=dict(gridcolor="#112240"),
        showlegend=False,
        title=dict(text="Retorno por activo en el periodo", font=dict(color="#64ffda", size=14))
    )
    st.plotly_chart(fig_bar, use_container_width=True)

# ── FILA 2: Valor actual + Ganancia por activo ───────────────
st.markdown('<p class="sec">💵 Detalle por Activo</p>', unsafe_allow_html=True)

tabla_data = []
for i, t in enumerate(tickers_ok):
    tabla_data.append({
        "Ticker":          t,
        "Invertido ($)":   f"${montos_ok[i]:,.0f}",
        "Valor Actual ($)":f"${valor_actual[i]:,.0f}",
        "G/P ($)":         f"{'+'if ganancia_usd[i]>=0 else ''}${ganancia_usd[i]:,.0f}",
        "Retorno (%)":     f"{retorno_activo[t]*100:+.1f}%",
        "Volatilidad Anual":f"{vol_activo[t]*100:.1f}%",
        "Peso en Portafolio":f"{pesos[i]*100:.1f}%"
    })

df_tabla = pd.DataFrame(tabla_data).set_index("Ticker")
st.dataframe(df_tabla, use_container_width=True, height=220)

# ── FILA 3: Precios históricos + Correlación ─────────────────
st.markdown('<p class="sec">📈 Comportamiento Histórico y Diversificación</p>', unsafe_allow_html=True)
col_hist, col_corr = st.columns([3, 2])

with col_hist:
    precios_norm = precios / precios.iloc[0] * 100
    fig_hist = go.Figure()
    for i, t in enumerate(tickers_ok):
        fig_hist.add_trace(go.Scatter(
            x=precios_norm.index,
            y=precios_norm[t],
            name=t,
            line=dict(color=colores_pie[i % len(colores_pie)], width=2),
            hovertemplate=f"<b>{t}</b><br>%{{x}}<br>Valor: %{{y:.1f}}<extra></extra>"
        ))
    fig_hist.add_hline(y=100, line_dash="dot", line_color="#8892b0", opacity=0.4)
    fig_hist.update_layout(
        height=360, paper_bgcolor="#0a0f1e", plot_bgcolor="#0a0f1e",
        font=dict(color="#8892b0"),
        margin=dict(l=10,r=10,t=30,b=10),
        yaxis=dict(title="Precio indexado (Base=100)", gridcolor="#112240"),
        xaxis=dict(gridcolor="#112240"),
        legend=dict(bgcolor="#112240", bordercolor="#233554", borderwidth=1,
                    orientation="h", yanchor="bottom", y=1.01),
        title=dict(text="Evolución de precios (Base = 100)", font=dict(color="#64ffda", size=14))
    )
    st.plotly_chart(fig_hist, use_container_width=True)

with col_corr:
    fig_corr = go.Figure(go.Heatmap(
        z=corr_matrix.values,
        x=tickers_ok, y=tickers_ok,
        colorscale=[
            [0.0,  "#e94560"],
            [0.5,  "#0a0f1e"],
            [1.0,  "#64ffda"]
        ],
        zmid=0, zmin=-1, zmax=1,
        text=np.round(corr_matrix.values, 2),
        texttemplate="%{text}",
        textfont=dict(size=12, color="white"),
        showscale=True,
        colorbar=dict(tickfont=dict(color="#8892b0"))
    ))
    fig_corr.update_layout(
        height=360, paper_bgcolor="#0a0f1e", plot_bgcolor="#0a0f1e",
        font=dict(color="#8892b0"),
        margin=dict(l=10,r=10,t=40,b=10),
        title=dict(
            text="Correlación entre activos<br><sup>Cerca de 0 = mejor diversificación</sup>",
            font=dict(color="#64ffda", size=14)
        )
    )
    st.plotly_chart(fig_corr, use_container_width=True)

# ── FILA 4: Diagnóstico inteligente ──────────────────────────
st.markdown('<p class="sec">🩺 Diagnóstico del Portafolio</p>', unsafe_allow_html=True)
col_d1, col_d2 = st.columns(2)

with col_d1:
    # Análisis de concentración
    peso_max    = max(pesos)
    ticker_max  = tickers_ok[np.argmax(pesos)]
    peso_top3   = sorted(pesos, reverse=True)[:3]

    if peso_max > 0.40:
        st.markdown(f"""<div class="danger-box">
            <b>⚠️ Alta concentración en {ticker_max}</b><br>
            Tienes el <b>{peso_max*100:.0f}%</b> de tu portafolio en un solo activo.
            Si cae, tu portafolio se ve muy afectado.
            Considera redistribuir para no superar el 30% por activo.
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""<div class="insight-box">
            <b>✅ Concentración aceptable</b><br>
            Tu activo más pesado es <b>{ticker_max}</b> con {peso_max*100:.0f}%.
            Ningún activo domina peligrosamente el portafolio.
        </div>""", unsafe_allow_html=True)

    # Análisis de correlación
    if upper_tri.mean() > 0.7:
        st.markdown(f"""<div class="danger-box">
            <b>🔴 Baja diversificación — correlación alta ({upper_tri.mean():.2f})</b><br>
            Tus activos se mueven muy juntos. Cuando el mercado cae,
            todos caen al mismo tiempo. Considera agregar activos de
            diferentes sectores o tipos (bonos, commodities, internacional).
        </div>""", unsafe_allow_html=True)
    elif upper_tri.mean() > 0.4:
        st.markdown(f"""<div class="warn-box">
            <b>🟡 Diversificación moderada (correlación: {upper_tri.mean():.2f})</b><br>
            Hay cierta correlación entre tus activos. Podrías mejorar
            agregando activos de sectores menos relacionados.
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""<div class="insight-box">
            <b>✅ Buena diversificación (correlación: {upper_tri.mean():.2f})</b><br>
            Tus activos no se mueven todos en la misma dirección.
            Eso reduce el riesgo total del portafolio.
        </div>""", unsafe_allow_html=True)

with col_d2:
    # Análisis de Sharpe
    if sharpe > 1:
        st.markdown(f"""<div class="insight-box">
            <b>✅ Sharpe Ratio bueno ({sharpe:.2f})</b><br>
            Por cada unidad de riesgo que tomas, obtienes {sharpe:.2f} unidades
            de retorno extra sobre la tasa libre de riesgo ({tasa_rf*100:.1f}%).
            Un Sharpe mayor a 1 se considera bueno en la industria.
        </div>""", unsafe_allow_html=True)
    elif sharpe > 0:
        st.markdown(f"""<div class="warn-box">
            <b>🟡 Sharpe Ratio regular ({sharpe:.2f})</b><br>
            Tu portafolio genera retorno, pero el riesgo que tomas
            no está bien compensado aún. Considera reducir activos
            muy volátiles o con bajo rendimiento.
        </div>""", unsafe_allow_html=True)
    else:
        st.markdown(f"""<div class="danger-box">
            <b>🔴 Sharpe Ratio negativo ({sharpe:.2f})</b><br>
            Tu portafolio rinde menos que la tasa libre de riesgo ({tasa_rf*100:.1f}%).
            Estarías mejor en instrumentos de renta fija.
        </div>""", unsafe_allow_html=True)

    # Activo estrella y activo rezagado
    mejor_t   = tickers_ok[np.argmax([retorno_activo[t] for t in tickers_ok])]
    peor_t    = tickers_ok[np.argmin([retorno_activo[t] for t in tickers_ok])]
    mejor_ret = retorno_activo[mejor_t] * 100
    peor_ret  = retorno_activo[peor_t]  * 100

    st.markdown(f"""<div class="insight-box">
        <b>🏆 Mejor activo del periodo: {mejor_t}</b> → {mejor_ret:+.1f}%<br>
        <b>📉 Peor activo del periodo: {peor_t}</b> → {peor_ret:+.1f}%<br><br>
        La diferencia entre el mejor y el peor es de
        <b>{mejor_ret - peor_ret:.1f} puntos porcentuales</b>.
        {'Una brecha alta sugiere que algunos activos están arrastrando el rendimiento.' if mejor_ret - peor_ret > 30 else 'Los activos tienen un desempeño relativamente homogéneo.'}
    </div>""", unsafe_allow_html=True)

# ── FOOTER ───────────────────────────────────────────────────
st.markdown("---")
st.caption(
    "💼 **PortfolioCheck** · Datos en tiempo real vía yfinance (Yahoo Finance) · "
    "Cálculos: Retorno, Volatilidad, Sharpe Ratio, Correlación, Diversificación · "
    "Universidad Panamericana 2026 · Seminario de Especialización en Finanzas"
)
