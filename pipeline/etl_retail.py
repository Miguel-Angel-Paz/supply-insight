# pipeline/etl_retail.py
import pandas as pd
import numpy as np

# -------------------------
# Configuración de Entradas
# -------------------------
ARCHIVOS = {
    "WM": "datos/INDICADORES_WM_V3.xlsx",
    "SORIANA": "datos/INDICADORES_SORIANA_V3.xlsx"
}

HOJAS = [
    "Sellout_pesos", "Stock_Und", "Sellout_Und", 
    "Agotado", "Venta 0", "Venta Lenta", "SOSA", "DOH"
]

# -------------------------
# Funciones de Limpieza
# -------------------------
def limpiar_texto(df):
    # Normalizamos nombres de columnas a minúsculas (Profesional para SQL)
    df.columns = df.columns.str.strip().str.lower()
    
    # Normalizamos contenido a MAYÚSCULAS para evitar errores de cruce
    for col in df.select_dtypes(include=['object']).columns:
        df[col] = df[col].astype(str).str.strip().str.upper()
    return df

def crear_id(df):
    # Creamos llave única para poder unir las 8 pestañas sin errores
    columnas_id = ['year', 'week', 'codigo_local_cadena', 'sku_cadena']
    for col in columnas_id:
        df[col] = df[col].astype(str)
    
    df['id'] = df['year'] + "-" + df['week'] + "-" + df['codigo_local_cadena'] + "-" + df['sku_cadena']
    return df

# -------------------------
# Procesamiento de Cadenas
# -------------------------
def procesar_cadena(nombre_cadena, ruta_archivo):
    print(f"\n🚀 Procesando: {nombre_cadena}")
    df_maestro = None
    excel_file = pd.ExcelFile(ruta_archivo)
    
    for nombre_hoja in HOJAS:
        print(f"   📄 Extrayendo y uniendo: {nombre_hoja}")

        hoja_real = next((h for h in excel_file.sheet_names if h.strip().lower() == nombre_hoja.lower()), None)
        
        if hoja_real:
            df_temp = pd.read_excel(excel_file, sheet_name=hoja_real)
            df_temp = limpiar_texto(df_temp)
            df_temp = crear_id(df_temp)
            
            # ---------------------------------------------------------
            # CAMBIO AQUÍ: Agregamos 'cliente' a la lista de columnas fijas
            # Esto evita que Python intente unirla como si fuera una métrica nueva
            # ---------------------------------------------------------
            columnas_fijas = [
                'id', 'year', 'week', 'holding', 'subcadena', 'codigo_local_proveedor', 
                'codigo_local_cadena', 'local', 'categoria', 'marca', 'sku_proveedor', 
                'sku_cadena', 'producto', 'categoria1', 'categoria2', 'estado', 'cliente' # <-- IMPORTANTE
            ]
            
            # Filtramos para que 'metricas' solo contenga lo que NO está en columnas_fijas
            # pero mantenemos el 'id' para poder hacer el merge
            metricas = [c for c in df_temp.columns if c not in columnas_fijas or c == 'id']
            df_solo_metricas = df_temp[metricas]

            if df_maestro is None:
                df_maestro = df_temp
            else:
                # Al hacer el merge, ya no habrá conflicto porque 'cliente' 
                # ya no está en df_solo_metricas
                df_maestro = pd.merge(df_maestro, df_solo_metricas, on='id', how='left')
    
    return df_maestro.fillna(0)


# -------------------------
# Consolidación Final
# -------------------------
def consolidar_y_preparar_final(lista_dfs):
    # 1. Unión de todas las cadenas (Walmart + Soriana)
    df_final = pd.concat(lista_dfs, ignore_index=True)
    
    # 2. Metadata de negocio
    df_final['cliente'] = 'ESSITY_MX'
    
    # 3. Renombrado Maestro (Agregamos los nombres "sucios" que detectó el error)
    # Esto asegura que 'sell out_mxn' se convierta en 'sellout_pesos' antes de ir a SQL
    df_final = df_final.rename(columns={
        'sell out_mxn': 'sellout_pesos', 
        'sellout_pesos': 'sellout_pesos',
        'sellout_und': 'sellout_und',
        'stock': 'stock_und',
        'stock_und': 'stock_und',
        'venta_unidades_dia': 'sellout_und',
        'agotado': 'agotado_pct',
        'venta 0': 'venta_cero_pct',
        'venta0': 'venta_cero_pct',
        'venta lenta': 'venta_lenta_pct',
        'venta_lenta': 'venta_lenta_pct',
        'sosa': 'smart_osa_pct',
        'doh': 'doh'
    })

    # ---------------------------------------------------------
    # 4. EL FILTRO QUE TE FALTA (LA CLAVE DEL ÉXITO)
    # Definimos EXACTAMENTE las columnas que existen en tu CREATE TABLE de MySQL
    # ---------------------------------------------------------
    columnas_sql = [
        'id', 'cliente', 'year', 'week', 'holding', 'subcadena', 
        'codigo_local_proveedor', 'codigo_local_cadena', 'local', 
        'categoria', 'marca', 'sku_proveedor', 'sku_cadena', 'producto', 
        'categoria1', 'categoria2', 'estado', 'sellout_pesos', 
        'sellout_und', 'stock_und', 'agotado_pct', 'venta_cero_pct', 
        'venta_lenta_pct', 'smart_osa_pct', 'doh'
    ]
    
    # Esta línea selecciona solo las columnas permitidas. 
    # Cualquier columna que no esté en la lista (como 'sell out_mxn' si no se renombró)
    # es eliminada del DataFrame antes de enviarlo a la base de datos.
    df_final = df_final[[col for col in columnas_sql if col in df_final.columns]]
    
    return df_final.fillna(0)
