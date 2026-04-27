import pyodbc
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

# Configuración de estilo
plt.style.use('default')
sns.set_palette("husl")

# ============================
# CONEXIÓN A SQL SERVER
# ============================
server = r'DESKTOP-5FOKKVF\SQLEXPRESS'
database = 'RESTAURANTE'

def get_connection():
    return pyodbc.connect(
        f'DRIVER={{ODBC Driver 17 for SQL Server}};'
        f'SERVER={server};'
        f'DATABASE={database};'
        'Trusted_Connection=yes;'
    )

print("🔄 Conectando a la base de datos para evolución mensual...")

# ============================
# DATOS MENSUALES
# ============================
try:
    conn = get_connection()
    query_mensual = """
    SELECT 
        t.anio, 
        t.mes,
        SUM(o.cantidad * 5000) as ventas_clp,
        COUNT(o.id_opinion) as num_opiniones,
        AVG(CAST((c.atencion + c.experiencia + c.ambiente + c.comida) AS FLOAT) / 4) as satisfaccion_promedio
    FROM Opinion_Cliente o
    JOIN Dim_Tiempo t ON o.id_tiempo = t.id_tiempo
    JOIN Dim_Calificacion c ON o.id_calificacion = c.id_calificacion
    GROUP BY t.anio, t.mes
    ORDER BY t.anio, t.mes;
    """
    df_mensual = pd.read_sql(query_mensual, conn)
    conn.close()
    
    # Crear fecha de manera segura
    df_mensual['fecha_str'] = (df_mensual['anio'].astype(str) + '-' + 
                              df_mensual['mes'].astype(str).str.zfill(2) + '-01')
    df_mensual['fecha'] = pd.to_datetime(df_mensual['fecha_str'])
    
    print(f"✅ Datos mensuales cargados: {len(df_mensual)} registros")
    
except Exception as e:
    print(f"❌ Error: {e}")
    df_mensual = pd.DataFrame()

# ============================
# CREAR GRÁFICO DE EVOLUCIÓN MENSUAL
# ============================
if not df_mensual.empty:
    plt.figure(figsize=(15, 8))
    
    # Crear el gráfico principal
    plt.plot(df_mensual['fecha'], df_mensual['ventas_clp']/1000000, 
             linewidth=3, color='#1f77b4', marker='o', markersize=6,
             markerfacecolor='white', markeredgewidth=2, markeredgecolor='#1f77b4',
             label='Ventas Mensuales')
    
    # Agregar línea de tendencia
    x_numeric = np.arange(len(df_mensual))
    z = np.polyfit(x_numeric, df_mensual['ventas_clp']/1000000, 1)
    p = np.poly1d(z)
    plt.plot(df_mensual['fecha'], p(x_numeric), 
             linewidth=2, color='red', linestyle='--', alpha=0.8,
             label=f'Tendencia (pendiente: {z[0]:+.2f}M/mes)')
    
    # Sombreado del área bajo la curva
    plt.fill_between(df_mensual['fecha'], df_mensual['ventas_clp']/1000000, 
                     alpha=0.3, color='#1f77b4')
    
    # Destacar máximos y mínimos
    max_venta = df_mensual.loc[df_mensual['ventas_clp'].idxmax()]
    min_venta = df_mensual.loc[df_mensual['ventas_clp'].idxmin()]
    
    plt.scatter(max_venta['fecha'], max_venta['ventas_clp']/1000000, 
                color='green', s=100, zorder=5, marker='^', 
                label=f'Máximo: {max_venta["ventas_clp"]/1000000:.1f}M')
    plt.scatter(min_venta['fecha'], min_venta['ventas_clp']/1000000, 
                color='red', s=100, zorder=5, marker='v',
                label=f'Mínimo: {min_venta["ventas_clp"]/1000000:.1f}M')
    
    # Anotaciones para máximos y mínimos
    plt.annotate(f'Máximo\n{max_venta["anio"]}-{max_venta["mes"]:02d}\n${max_venta["ventas_clp"]/1000000:.1f}M',
                xy=(max_venta['fecha'], max_venta['ventas_clp']/1000000),
                xytext=(10, 20), textcoords='offset points',
                bbox=dict(boxstyle='round,pad=0.5', fc='lightgreen', alpha=0.7),
                arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
    
    plt.annotate(f'Mínimo\n{min_venta["anio"]}-{min_venta["mes"]:02d}\n${min_venta["ventas_clp"]/1000000:.1f}M',
                xy=(min_venta['fecha'], min_venta['ventas_clp']/1000000),
                xytext=(10, -30), textcoords='offset points',
                bbox=dict(boxstyle='round,pad=0.5', fc='lightcoral', alpha=0.7),
                arrowprops=dict(arrowstyle='->', connectionstyle='arc3,rad=0'))
    
    # Formato del gráfico
    plt.title('Evolución Mensual de Ventas - Análisis de Tendencia', 
              fontsize=18, fontweight='bold', pad=20)
    plt.xlabel('Período', fontsize=14, fontweight='bold')
    plt.ylabel('Ventas (Millones CLP)', fontsize=14, fontweight='bold')
    plt.legend(fontsize=12, loc='upper left', frameon=True, fancybox=True, shadow=True)
    plt.grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
    plt.xticks(rotation=45)
    
    # Añadir estadísticas en el gráfico
    promedio = df_mensual['ventas_clp'].mean()/1000000
    plt.axhline(y=promedio, color='orange', linestyle=':', linewidth=2, alpha=0.8)
    plt.text(df_mensual['fecha'].iloc[-1], promedio + (max_venta['ventas_clp']/1000000 * 0.05), 
             f'Promedio: ${promedio:.1f}M', 
             ha='right', va='bottom', fontsize=11,
             bbox=dict(boxstyle="round,pad=0.3", facecolor='orange', alpha=0.7))
    
    # Formato de fechas en el eje X
    plt.gca().xaxis.set_major_locator(plt.MaxNLocator(12))
    plt.tight_layout()
    
    # Mostrar información adicional
    plt.figtext(0.02, 0.02, f'Período: {df_mensual["anio"].min()}-{df_mensual["anio"].max()} | '
                           f'Total meses: {len(df_mensual)} | '
                           f'Crecimiento: {((df_mensual["ventas_clp"].iloc[-1]/df_mensual["ventas_clp"].iloc[0])-1)*100:+.1f}%',
                fontsize=10, style='italic')
    
    plt.show()
    
    # ============================
    # ESTADÍSTICAS DETALLADAS
    # ============================
    print("\n" + "="*60)
    print("📊 ANÁLISIS MENSUAL DETALLADO")
    print("="*60)
    print(f"📈 Ventas promedio mensual: ${df_mensual['ventas_clp'].mean()/1000000:,.1f}M CLP")
    print(f"📊 Desviación estándar: ${df_mensual['ventas_clp'].std()/1000000:,.1f}M CLP")
    print(f"🎯 Coeficiente de variación: {(df_mensual['ventas_clp'].std()/df_mensual['ventas_clp'].mean())*100:.1f}%")
    
    print(f"\n🔝 MEJOR MES:")
    print(f"   {max_venta['anio']}-{max_venta['mes']:02d}: ${max_venta['ventas_clp']/1000000:.1f}M CLP")
    
    print(f"\n🔻 PEOR MES:")
    print(f"   {min_venta['anio']}-{min_venta['mes']:02d}: ${min_venta['ventas_clp']/1000000:.1f}M CLP")
    
    print(f"\n📊 TENDENCIA:")
    if z[0] > 0:
        print(f"   ✅ Crecimiento de ${z[0]:.2f}M por mes")
    else:
        print(f"   ❌ Decrecimiento de ${abs(z[0]):.2f}M por mes")
    
    print("="*60)
    
else:
    print("❌ No se pudieron cargar los datos mensuales")