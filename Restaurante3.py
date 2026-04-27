import pyodbc
import pandas as pd
import matplotlib.pyplot as plt
from sklearn.linear_model import LinearRegression
import numpy as np
import matplotlib.ticker as mtick

# Conexión a SQL Server
server = r'DESKTOP-5FOKKVF\SQLEXPRESS'
database = 'RESTAURANTE'

conn = pyodbc.connect(
    f'DRIVER={{ODBC Driver 17 for SQL Server}};'
    f'SERVER={server};'
    f'DATABASE={database};'
    'Trusted_Connection=yes;'
)

# Consultar ventas agrupadas por año
query = """
SELECT t.anio, SUM(o.cantidad * 5000) as ventas_clp -- suponiendo que cada venta = $5000 CLP
FROM Opinion_Cliente o
JOIN Dim_Tiempo t ON o.id_tiempo = t.id_tiempo
GROUP BY t.anio
ORDER BY t.anio;
"""
df = pd.read_sql(query, conn)
conn.close()

# Modelo de regresión lineal
X = df["anio"].values.reshape(-1, 1)
y = df["ventas_clp"].values
model = LinearRegression()
model.fit(X, y)

# Predicción 2026
anio_futuro = np.array([[2026]])
prediccion_2026 = model.predict(anio_futuro)[0]
print(f"Predicción de ventas 2026: ${prediccion_2026:,.0f} CLP")

# Agregar predicción al DataFrame
df_pred = pd.concat([df, pd.DataFrame({"anio": [2026], "ventas_clp": [prediccion_2026]})])

# Gráfico de líneas
plt.figure(figsize=(10,6))
plt.plot(df["anio"], df["ventas_clp"], marker="o", color="blue", label="Histórico")
plt.plot(2026, prediccion_2026, marker="o", color="orange", markersize=10, label="Predicción 2026")

# Formato pesos chilenos
plt.gca().yaxis.set_major_formatter(mtick.StrMethodFormatter('${x:,.0f}'))

# Etiquetas sobre los puntos
for i, row in df_pred.iterrows():
    plt.text(row["anio"], row["ventas_clp"] + (0.02 * row["ventas_clp"]),
             f"${int(row['ventas_clp']):,}".replace(",", "."),
             ha="center", fontsize=9, fontweight="bold")

plt.title("Ventas anuales en pesos chilenos (2022–2026 con Predicción)")
plt.xlabel("Año")
plt.ylabel("Ventas (CLP)")
plt.legend()
plt.grid(True, linestyle="--", alpha=0.7)
plt.tight_layout()
plt.show()
