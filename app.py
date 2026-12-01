import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

st.set_page_config(
    page_title="Validación SAT y Calidad de Datos",
    page_icon="📊",
    layout="wide",
)

st.title("📊 Sistema de Validación SAT y Actualización de Base de Clientes")
st.markdown(
    "Proyecto de análisis, depuración y control de validación masiva de RFC ante el SAT."
)

# Barra lateral: Carga opcional de datos en vivo y filtros
st.sidebar.header("⚙️ Configuración y Filtros")
archivo_subido = st.sidebar.file_uploader(
    "Subir otra base limpia (.csv) opcional", type=["csv"]
)

if archivo_subido is not None:
    df = pd.read_csv(archivo_subido)
else:
    df = pd.read_csv("base_sat_dashboard.csv")

# Asegurar tipos de datos consistentes
df["Tiene_CP"] = df["Tiene_CP"].astype(bool)
df["Analizado"] = df["Analizado"].astype(bool)
df["CP"] = df["CP"].fillna("SIN CP").astype(str)

# Filtros laterales
estatus_opciones = ["Todos"] + sorted(df["Estatus_SAT"].unique().tolist())
estatus_sel = st.sidebar.selectbox("Filtrar por Estatus SAT", estatus_opciones)

cp_opciones = ["Todos", "Con CP", "Sin CP"]
cp_sel = st.sidebar.selectbox("Filtrar por Código Postal", cp_opciones)

df_filtrado = df.copy()
if estatus_sel != "Todos":
    df_filtrado = df_filtrado[df_filtrado["Estatus_SAT"] == estatus_sel]
if cp_sel == "Con CP":
    df_filtrado = df_filtrado[df_filtrado["Tiene_CP"]]
elif cp_sel == "Sin CP":
    df_filtrado = df_filtrado[~df_filtrado["Tiene_CP"]]

# --- MÉTRICAS PRINCIPALES (KPIs) ---
total_reg = len(df)
con_cp = int(df["Tiene_CP"].sum())
sin_cp = total_reg - con_cp
pct_sin_cp = (sin_cp / total_reg * 100) if total_reg > 0 else 0

analizados = int(df["Analizado"].sum())
pendientes = total_reg - analizados
avance_pct = (analizados / total_reg * 100) if total_reg > 0 else 0

activos = int((df["Estatus_SAT"] == "ACTIVO").sum())

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total de Registros", total_reg)
col2.metric("Avance de Validación", f"{avance_pct:.1f}%", f"{pendientes} pendientes")
col3.metric("Sin Código Postal", f"{sin_cp} ({pct_sin_cp:.1f}%)", f"{con_cp} completos")
col4.metric("RFC Activos en SAT", activos, f"de {total_reg} registros")

st.divider()

# --- PESTAÑAS DE PRESENTACIÓN ---
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "📈 Resultados y Gráficas",
        "📍 Auditoría de Código Postal",
        "🗂️ Base Limpia y Actualización",
        "ℹ️ Resumen del Proyecto",
    ]
)

with tab1:
    st.subheader("Análisis Visual de Calidad de Datos y Respuesta SAT")
    g1, g2 = st.columns(2)

    with g1:
        st.markdown("**Gráfica 1: Disponibilidad de Código Postal**")
        fig1, ax1 = plt.subplots(figsize=(6, 4))
        conteo_cp = (
            df["Tiene_CP"]
            .map({True: "Con CP (5 dígitos)", False: "Sin CP / Incompleto"})
            .value_counts()
        )
        colores_cp = ["#2e7d32" if "Con" in idx else "#c62828" for idx in conteo_cp.index]
        bars1 = ax1.bar(conteo_cp.index, conteo_cp.values, color=colores_cp)
        ax1.set_ylabel("Cantidad de registros")
        ax1.set_ylim(0, max(conteo_cp.values) + 2)
        for bar in bars1:
            yval = bar.get_height()
            ax1.text(
                bar.get_x() + bar.get_width() / 2,
                yval + 0.2,
                int(yval),
                ha="center",
                fontweight="bold",
            )
        st.pyplot(fig1)

    with g2:
        st.markdown("**Gráfica 2: Resultados de Validación SAT y Avance**")
        fig2, ax2 = plt.subplots(figsize=(6, 4))
        conteo_sat = df["Estatus_SAT"].value_counts()
        bars2 = ax2.barh(conteo_sat.index, conteo_sat.values, color="#1565c0")
        ax2.set_xlabel("Cantidad de registros")
        ax2.set_xlim(0, max(conteo_sat.values) + 2)
        for bar in bars2:
            xval = bar.get_width()
            ax2.text(
                xval + 0.15,
                bar.get_y() + bar.get_height() / 2,
                int(xval),
                va="center",
                fontweight="bold",
            )
        st.pyplot(fig2)

with tab2:
    st.subheader("Registros sin Código Postal o Pendientes de Revisión")
    st.write(
        "Estos registros requieren actualización de domicilio fiscal antes de emitir o validar CFDI 4.0:"
    )
    df_sin_cp = df[~df["Tiene_CP"]][
        ["RFC", "Razon_Social", "Domicilio", "CP", "Tipo_Contribuyente", "Estatus_SAT"]
    ]
    if df_sin_cp.empty:
        st.success("Todos los registros cuentan con Código Postal válido.")
    else:
        st.dataframe(df_sin_cp, use_container_width=True)

    st.subheader("Registros Pendientes de Análisis SAT")
    df_pendientes = df[~df["Analizado"]][
        ["RFC", "Razon_Social", "CP", "Tipo_Contribuyente", "Estatus_SAT"]
    ]
    if df_pendientes.empty:
        st.success("Todos los registros han sido analizados.")
    else:
        st.dataframe(df_pendientes, use_container_width=True)

with tab3:
    st.subheader("Base de Datos Limpia y Consolidada")
    st.dataframe(df_filtrado, use_container_width=True)

    # Botón para descargar base limpia en CSV
    csv_limpio = df_filtrado.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="⬇️ Descargar Base Limpia (.csv)",
        data=csv_limpio,
        file_name="base_clientes_actualizada.csv",
        mime="text/csv",
    )

    # Botón para descargar archivo TXT listo para el validador masivo del SAT
    df_txt = pd.DataFrame(
        {
            "NumRegistro": range(1, len(df_filtrado) + 1),
            "RFC": df_filtrado["RFC"],
            "espacio": "",
        }
    )
    txt_sat = df_txt.to_csv(sep="|", index=False, header=False).encode("utf-8")
    st.download_button(
        label="⬇️ Descargar Archivo Masivo SAT (.txt con pipes)",
        data=txt_sat,
        file_name="Clientes_SAT_validacion.txt",
        mime="text/plain",
    )

with tab4:
    st.subheader("Mejoras Implementadas en el Flujo de Datos")
    st.markdown(
        """
        1. **Extracción y Limpieza Automatizada:** Normalización de codificación UTF-8, limpieza de caracteres especiales en RFC y Razón Social, y extracción por expresiones regulares del Código Postal (5 dígitos).
        2. **Control de Calidad de Datos:** Identificación automática de clientes/proveedores sin Código Postal y clasificación entre Persona Física (13 caracteres) y Persona Moral (12 caracteres).
        3. **Seguimiento de Avance SAT:** Integración de los estatus de validación para distinguir registros activos, observados y pendientes de análisis.
        4. **Exportación Lista para Operación:** Generación directa tanto de la base limpia en CSV como del archivo `.txt` delimitado por `|` requerido por el portal del SAT.
        """
    )
