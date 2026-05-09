# pipeline/main.py
import etl_retail as etl
import database as db

def ejecutar_pipeline_maestro():
    """
    Punto de entrada: Coordina la extracción, transformación y carga (ETL)
    """
    print("--- 🤖 INICIANDO SISTEMA SUPPLY INSIGHT ---")
    
    try:
        # -------------------------
        # 1. Extracción y Limpieza
        # -------------------------
        df_wm = etl.procesar_cadena("WALMART", etl.ARCHIVOS["WM"])
        df_soriana = etl.procesar_cadena("SORIANA", etl.ARCHIVOS["SORIANA"])
        
        # -------------------------
        # 2. Transformación Final
        # -------------------------
        # Delegamos la unión y el renombrado al módulo ETL
        df_final = etl.consolidar_y_preparar_final([df_wm, df_soriana])
        
        # -------------------------
        # 3. Carga a MySQL
        # -------------------------
        print(f"\n💾 Guardando {len(df_final)} registros en la base de datos...")
        db.guardar_datos(df_final, "fact_inventario")
        
        print("\n✅ PROCESO COMPLETADO EXITOSAMENTE")

    except Exception as e:
        print(f"\n❌ ERROR CRÍTICO EN EL SISTEMA: {str(e)}")

if __name__ == "__main__":
    ejecutar_pipeline_maestro()
