# Importar librerias
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import plotly.graph_objects as go
from sklearn.preprocessing import MinMaxScaler
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sqlalchemy import create_engine
from pymongo import MongoClient
import requests
from bs4 import BeautifulSoup

import xml.etree.ElementTree as ET
import re

# Extraer los datos

def extraer_ventas_sql():
    """Extrae ventas históricas desde MySQL."""
    print("Extrayendo ventas desde MySQL...")
    usuario   = "root"
    password  = ""
    host      = "localhost"
    puerto    = "3306"
    base_datos = "retail_db"

    conexion = create_engine(
        f"mysql+pymysql://{usuario}:{password}@{host}:{puerto}/{base_datos}"
    )
    df = pd.read_sql("SELECT * FROM ventas_historicas", conexion)
    print(f"{len(df):,} registros cargados desde MySQL correctamente.")
    return df

def extraer_perfiles_mongo():
    """Extrae perfiles de usuarios desde MongoDB."""
    print("[Extrayendo perfiles desde MongoDB...")
    cliente    = MongoClient("mongodb://localhost:27017/")
    mongo_db   = cliente["retail_db"]
    coleccion  = mongo_db["perfiles_usuarios"]

    perfiles = list(coleccion.find())
    df = pd.DataFrame(perfiles)

    # Eliminar columna interna de MongoDB antes de cualquier procesamiento
    if "_id" in df.columns:
        df = df.drop(columns=["_id"])

    print(f"{len(df):,} perfiles cargados desde MongoDB correctamente.")
    return df


def extraer_inventario_csv():
    """Extrae inventario desde archivo CSV."""
    print("Extrayendo inventario desde CSV...")
    df = pd.read_csv("inventario.csv")
    print(f"{len(df):,} filas cargadas desde inventario.csv.")
    return df


def extraer_logs_txt():
    """Leer y extraer informacion de logs"""
    print("Leer y extraer logs del servidor con RegEx...")
    logs   = []
    patron = r'(\d+\.\d+\.\d+\.\d+).*\[(.*?)\].*"(GET|POST) (.*?)" (\d+) ([0-9.]+)'

    with open("logs_servidor.txt", "r", encoding="utf-8") as archivo:
        for linea in archivo:
            resultado = re.search(patron, linea)
            if resultado:
                logs.append({
                    "ip_usuario"     : resultado.group(1),
                    "timestamp"      : resultado.group(2),
                    "metodo_http"    : resultado.group(3),
                    "endpoint"       : resultado.group(4),
                    "codigo_estado"  : int(resultado.group(5)),
                    "tiempo_respuesta": float(resultado.group(6))
                })

    df = pd.DataFrame(logs)
    print(f"{len(df):,} entradas de log.")
    return df


def extraer_catalogos_xml():
    """Extrae catálogo de productos desde XML"""
    print("Extrayendo catálogos desde XML...")
    arbol = ET.parse("catalogos.xml")
    raiz  = arbol.getroot()
    catalogos = []

    for producto in raiz.findall("producto"):
        catalogos.append({
            "id_producto"      : producto.find("id").text,
            "categoria_producto": producto.find("categoria").text
        })

    df = pd.DataFrame(catalogos)
    print(f"{len(df)} productos cargados desde XML correctamente.")
    return df


def extraer_metas_excel():
    """Extrae metas anuales desde Excel."""
    print("Extrayendo metas desde Excel...")
    df = pd.read_excel("metas_anuales.xlsx")
    print(f"{len(df)} registros cargados desde metas_anuales.xlsx.")
    return df


def extraer_tipo_cambio_api():
    """Consulta tipos de cambio desde API REST"""
    print("Consultando API REST de tipos de cambio...")
    try:
        url      = "https://api.exchangerate-api.com/v4/latest/USD"
        respuesta = requests.get(url, timeout=8)
        respuesta.raise_for_status()
        datos    = respuesta.json()
        df       = pd.DataFrame(datos["rates"].items(), columns=["moneda", "tipo_cambio"])
        print(f"{len(df)} tipos de cambio obtenidos desde API.")
        return df
    except Exception as e:
        print(f"API falló: {e}")
        print("Usando tipos de cambio simulados.")
        return pd.DataFrame({
            "moneda"     : ["MXN", "EUR", "GBP", "CAD", "BRL"],
            "tipo_cambio": [17.15, 0.92, 0.79, 1.36, 4.97]
        })


def extraer_precios_scraping():
    """Extrae precios de la competencia mediante Web Scraping."""
    print("Web Scraping: precios de competencia...")
    try:
        url     = "https://books.toscrape.com/"
        headers = {"User-Agent": "Mozilla/5.0"}
        resp    = requests.get(url, headers=headers, timeout=8)
        resp.raise_for_status()
        soup    = BeautifulSoup(resp.text, "html.parser")

        precios = []
        for article in soup.find_all("article", class_="product_pod"):
            nombre = article.h3.a["title"]
            precio = article.find("p", class_="price_color").text.strip().replace("Â", "")
            precios.append({"producto": nombre, "precio_competencia": precio})

        df = pd.DataFrame(precios)
        print(f"{len(df)} productos scrapeados de la competencia.")
        return df
    except Exception as e:
        print(f"Scraping fallido: {e}")
        print("Simulando precios de competencia.")
        return pd.DataFrame({
            "producto"          : [f"Producto_Comp_{i}" for i in range(1, 21)],
            "precio_competencia": [f"£{round(x, 2)}" for x in np.random.uniform(10, 200, 20)]
        })

# Seccion de limpieza y transformacion

def limpiar_ventas(df):
    """Limpiar y normalizar el DataFrame de ventas."""
    print("\n Limpieza: ventas ")

    # Eliminar duplicados
    antes = len(df)
    df = df.drop_duplicates()
    print(f"Duplicados eliminados: {antes - len(df)}")

    # Renombrar llave para el merge
    df = df.rename(columns={"id_cliente": "customer_id"})

    # Normalizar región
    df["region"] = np.random.choice(["mx", "mex", "MEX", "Mexico"], size=len(df))
    df["region"] = df["region"].replace({"mx": "Mexico", "mex": "Mexico", "MEX": "Mexico"})

    # Columna extra de ingresos simulados
    df["ingresos_cliente"] = np.random.randint(5000, 50000, size=len(df))

    # Convertir fecha
    df["fecha"] = pd.to_datetime(df["fecha"], errors="coerce", dayfirst=True)

    # Filtrar montos negativos o cero
    df = df[df["monto"] > 0]

    print(f"Ventas limpias: {len(df):,} registros.")
    return df


def limpiar_perfiles(df):
    """Limpia el DataFrame de perfiles."""
    print("\n Limpieza: perfiles ")

    # Renombrar llave
    df = df.rename(columns={"id_cliente": "customer_id"})

    # Imputar nulos con mediana en columnas numéricas clave
    for col in ["ingreso_mensual", "puntos_lealtad", "gastos_mensuales"]:
        if col in df.columns:
            mediana = df[col].median()
            nulos   = df[col].isnull().sum()
            df[col] = df[col].fillna(mediana)
            print(f"    Imputados {nulos} nulos en '{col}' con mediana={mediana:.2f}")

    # Normalizar país
    mapa_pais = {
        "mex": "Mexico", "MX": "Mexico", "mx": "Mexico",
        "México": "Mexico", "col": "Colombia",
        "arg": "Argentina", "chile": "Chile"
    }
    if "pais" in df.columns:
        df["pais"] = df["pais"].replace(mapa_pais)

    # Columnas adicionales simuladas
    df["ultima_compra"] = pd.to_datetime(
        np.random.choice(["2024-01-01", "2024-03-15", "2024-06-20"], size=len(df))
    )
    df["visitas_web"]            = np.random.randint(1, 100, size=len(df))
    df["tiempo_promedio_sesion"] = np.random.randint(5, 120, size=len(df))
    df["carrito_promedio"]       = np.random.randint(1, 20, size=len(df))
    df["frecuencia_compra"]      = np.random.randint(1, 50, size=len(df))

    print(f"Perfiles limpios: {len(df):,} documentos.")
    return df


def limpiar_inventario(df):
    """Limpia el inventario de nulos."""
    print("\n Limpieza: inventario ")

    print(f"Nulos antes:\n{df.isnull().sum()[df.isnull().sum() > 0]}")

    # Limpiar numéricos con mediana y categóricos con moda
    for col in df.columns:
        if df[col].dtype in [np.float64, np.int64]:
            df[col] = df[col].fillna(df[col].median())
        else:
            df[col] = df[col].fillna(df[col].mode()[0])

    df = df.drop_duplicates()
    print(f"Inventario limpio: {len(df):,} registros.")
    return df


def escalar_variables(ventas_df, perfiles_df):
    """Aplicar Min-Max Scaler a las variables numericas"""
    print("\n Escalado Min-Max ")
    scaler = MinMaxScaler()

    vars_ventas = ["monto", "ingresos_cliente"]
    ventas_df[vars_ventas] = scaler.fit_transform(ventas_df[vars_ventas])

    vars_perfiles = ["puntos_lealtad", "gastos_mensuales"]
    vars_perfiles = [c for c in vars_perfiles if c in perfiles_df.columns]
    perfiles_df[vars_perfiles] = scaler.fit_transform(perfiles_df[vars_perfiles])

    print(f"Escaladas: {vars_ventas + vars_perfiles}")
    return ventas_df, perfiles_df


# Enriquecimiento de los datos

def enriquecer_datos(ventas_df, perfiles_df):
    """Aplicación de reglas de negocio."""
    print("\n Enriquecimiento ")

    master_df = pd.merge(ventas_df, perfiles_df, how="left", on="customer_id")
    print(f"    Join completado: {len(master_df):,} filas × {master_df.shape[1]} columnas.")

    # Segmentación con 5 categorías usando np.select
    condiciones = [
        (master_df["gastos_mensuales"] > 0.75) & (master_df["edad"] < 30),
        (master_df["gastos_mensuales"] > 0.75) & (master_df["edad"] >= 30),
        (master_df["gastos_mensuales"].between(0.40, 0.75)) & (master_df["frecuencia_compra"] > 25),
        (master_df["gastos_mensuales"].between(0.40, 0.75)),
    ]
    categorias = [
        "Premium Joven",
        "Premium Adulto",
        "Recurrente Activo",
        "Cliente Medio",
    ]
    master_df["segmento_cliente"] = np.select(condiciones, categorias, default="Cliente Básico")

    print("    Distribución de segmentos:")
    print(master_df["segmento_cliente"].value_counts().to_string(index=True))
    return master_df


#Analisis avanzado de los datos

def aplicar_pca_y_clustering(master_df):
    """Aplicar PCA y K-Means"""
    print("\n Análisis Avanzado: PCA y K-Means ")

    columnas_pca = [
        "monto", "puntos_lealtad", "ingresos_cliente",
        "gastos_mensuales", "edad", "visitas_web",
        "tiempo_promedio_sesion", "carrito_promedio", "frecuencia_compra"
    ]
    # Solo usar columnas disponibles
    columnas_pca = [c for c in columnas_pca if c in master_df.columns]
    pca_df = master_df[columnas_pca].dropna()

    # PCA
    pca        = PCA(n_components=3)
    componentes = pca.fit_transform(pca_df)

    pca_resultado = pd.DataFrame(componentes, columns=["PCA1", "PCA2", "PCA3"])

    # Varianza explicada
    varianza = pca.explained_variance_ratio_
    print("\n    Varianza explicada por componente:")
    for i, v in enumerate(varianza, 1):
        print(f"      PC{i}: {v*100:.2f}%")
    print(f"      Acumulada: {sum(varianza)*100:.2f}%")

    # Interpretación de loadings 
    loadings = pd.DataFrame(
        pca.components_.T,
        index=columnas_pca,
        columns=["PC1", "PC2", "PC3"]
    )
    print("\n    Loadings — variables más importantes por componente:")
    for pc in ["PC1", "PC2", "PC3"]:
        top3 = loadings[pc].abs().nlargest(3).index.tolist()
        print(f"      {pc} dominado por: {', '.join(top3)}")

    # K-Means clustering
    kmeans = KMeans(n_clusters=3, random_state=42, n_init=10)
    pca_resultado["cluster"] = kmeans.fit_predict(pca_resultado)

    print("\n Distribución de clusters:")
    print(pca_resultado["cluster"].value_counts().sort_index().to_string())

    return pca_resultado, varianza, columnas_pca, loadings


# Visualizaciones

def generar_boxplot(master_df):
    """Boxplot de montos de venta originales."""
    print("\n Visualización: Boxplot ")
    fig, ax = plt.subplots(figsize=(8, 5))
    ax.boxplot(master_df["monto"].dropna(), patch_artist=True,
               boxprops=dict(facecolor="#4c8bf5", color="#1a1a2e"),
               medianprops=dict(color="white", linewidth=2))
    ax.set_title("Distribución de Montos de Venta", fontweight="bold")
    ax.set_ylabel("Monto (USD)")
    ax.set_xlabel("Transacciones")
    ax.grid(axis="y", linestyle="--", alpha=0.5)
    plt.tight_layout()
    plt.savefig("boxplot_montos.png", dpi=150)
    plt.close()
    print("boxplot_montos.png guardado.")


def generar_scatter_pca(pca_resultado):
    """Scatter plot PCA1 vs PCA2 con colores por cluster."""
    print("\n Visualización: Scatter PCA ")
    colores = ["#06b6d4", "#22c55e", "#f97316"]
    fig, ax = plt.subplots(figsize=(8, 6))

    for cluster_id in sorted(pca_resultado["cluster"].unique()):
        subset = pca_resultado[pca_resultado["cluster"] == cluster_id]
        ax.scatter(subset["PCA1"], subset["PCA2"],
                   c=colores[cluster_id % len(colores)],
                   label=f"Cluster {cluster_id}",
                   alpha=0.7, s=15)

    ax.set_xlabel("PC1")
    ax.set_ylabel("PC2")
    ax.set_title("Segmentación de Clientes — PCA + K-Means", fontweight="bold")
    ax.legend()
    ax.grid(linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig("scatter_pca.png", dpi=150)
    plt.close()
    print("scatter_pca.png guardado.")


def generar_varianza_pca(varianza):
    """Gráfica de varianza explicada por componente PCA."""
    print("\n Visualización: Varianza PCA ")
    componentes  = ["PC1", "PC2", "PC3"]
    varianza_pct = [v * 100 for v in varianza]
    acumulada    = np.cumsum(varianza_pct)

    fig, ax = plt.subplots(figsize=(7, 5))
    bars = ax.bar(componentes, varianza_pct,
                  color=["#06b6d4", "#22c55e", "#f97316"],
                  label="Varianza por componente")
    ax.plot(componentes, acumulada, "o--", color="#1a1a2e",
            linewidth=2, label="Varianza acumulada")

    # Etiquetas encima de cada barra
    for bar, v, va in zip(bars, varianza_pct, acumulada):
        ax.text(bar.get_x() + bar.get_width() / 2,
                bar.get_height() + 0.5,
                f"{v:.1f}%", ha="center", fontsize=10, fontweight="bold")

    ax.set_ylabel("Varianza explicada (%)")
    ax.set_title("Varianza Explicada por Componente PCA", fontweight="bold")
    ax.legend()
    ax.set_ylim(0, max(acumulada) * 1.15)
    ax.grid(axis="y", linestyle="--", alpha=0.4)
    plt.tight_layout()
    plt.savefig("varianza_pca.png", dpi=150)
    plt.close()
    print("varianza_pca.png guardado.")


def generar_sankey(logs_df):
    """Sankey diagram del funnel de usuarios con datos reales de logs."""
    print("\n Visualización: Sankey Diagram ")

    usuarios_web     = len(logs_df)
    usuarios_carrito = len(logs_df[logs_df["endpoint"].str.contains("cart", case=False, na=False)])
    usuarios_pago    = len(logs_df[logs_df["endpoint"].str.contains("payment|checkout", case=False, na=False)])
    usuarios_compra  = len(logs_df[logs_df["codigo_estado"] == 200])

    # Fallback si logs no contienen esos endpoints
    if usuarios_carrito == 0:
        usuarios_carrito = int(usuarios_web * 0.70)
    if usuarios_pago == 0:
        usuarios_pago = int(usuarios_carrito * 0.60)
    if usuarios_compra == 0:
        usuarios_compra = int(usuarios_pago * 0.50)

    # Tasa de conversión final
    tasa_conversion = round(usuarios_compra / usuarios_web * 100, 1) if usuarios_web > 0 else 0

    fig = go.Figure(data=[go.Sankey(
        node=dict(
            pad=15, thickness=20,
            line=dict(color="black", width=0.5),
            label=["Visita Web", "Carrito", "Pago", "Compra Final"],
            color=["#4c8bf5", "#06b6d4", "#22c55e", "#f97316"]
        ),
        link=dict(
            source=[0, 1, 2],
            target=[1, 2, 3],
            value=[usuarios_carrito, usuarios_pago, usuarios_compra]
        )
    )])

    fig.update_layout(
        title_text=f"Flujo Real de Usuarios | Tasa de conversión: {tasa_conversion}%",
        font_size=12
    )
    fig.write_html("sankey_diagram.html")
    print(f"sankey_diagram.html guardado. | Tasa de conversión: {tasa_conversion}%")


# Exportacion de los datos

def exportar_master(master_df, pca_resultado):
    """Integra resultados PCA al master y exporta CSV + Parquet."""
    print("\n Exportación final ")

    # Alinear índices y agregar columnas PCA y cluster
    master_df = master_df.iloc[:len(pca_resultado)].copy()
    master_df["PCA1"]    = pca_resultado["PCA1"].values
    master_df["PCA2"]    = pca_resultado["PCA2"].values
    master_df["PCA3"]    = pca_resultado["PCA3"].values
    master_df["cluster"] = pca_resultado["cluster"].values

    if "_id" in master_df.columns:
        master_df = master_df.drop(columns=["_id"])

    # Exportar
    master_df.to_csv("data_master_clean.csv", index=False)
    master_df.to_parquet("data_master_clean.parquet", index=False)

    print(f"Exportados: {master_df.shape[0]:,} registros × {master_df.shape[1]} columnas.")
    return master_df

# Orquestador del pipeline
def main():
    
    print("  PIPELINE ETL — Retail Analytics")
    # Extraccion
    print("\n Extraccion de los datos")
    ventas_df    = extraer_ventas_sql()
    perfiles_df  = extraer_perfiles_mongo()
    inventario_df = extraer_inventario_csv()
    logs_df      = extraer_logs_txt()
    catalogos_df = extraer_catalogos_xml()
    metas_df     = extraer_metas_excel()
    api_df       = extraer_tipo_cambio_api()
    scraping_df  = extraer_precios_scraping()

    # Limpieza
    print("\nLimpieza y transformacion de datos")
    ventas_df    = limpiar_ventas(ventas_df)
    perfiles_df  = limpiar_perfiles(perfiles_df)
    inventario_df = limpiar_inventario(inventario_df)
    ventas_df, perfiles_df = escalar_variables(ventas_df, perfiles_df)

    # Enriquecoimiento
    print("\nEnriquecoimiento de los datos")
    master_df = enriquecer_datos(ventas_df, perfiles_df)

    # Analisis avanzado
    print("\n Analisis avanzado de datos")
    pca_resultado, varianza, columnas_pca, loadings = aplicar_pca_y_clustering(master_df)

    # Visualizaciones
    print("\nVisualizaciones")
    generar_boxplot(master_df)
    generar_scatter_pca(pca_resultado)
    generar_varianza_pca(varianza)
    generar_sankey(logs_df)

    # Exportacion de datos
    print("\nExportacion de datos")
    master_df = exportar_master(master_df, pca_resultado)

    # Resumen
    
    print(" Pipeline Completado Correctamente")
    print(f"  Registros finales : {master_df.shape[0]:,}")
    print(f"  Columnas finales  : {master_df.shape[1]}")
    print("\n  Archivos generados:")
    for archivo in [
        "data_master_clean.csv",
        "data_master_clean.parquet",
        "boxplot_montos.png",
        "scatter_pca.png",
        "varianza_pca.png",
        "sankey_diagram.html"
    ]:
        print(f"    - {archivo}")
    print("=" * 56)


if __name__ == "__main__":
    main()