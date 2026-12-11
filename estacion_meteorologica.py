import matplotlib.pyplot as plt
import requests
"""
se consulta la API publica de open-meteo para varias ciudades 
y transforma los datos en fichas estructuradas, calcula metricas semanales,
muestra un informe por consola y genera graficos comparativos
"""
#constantes y datos de inicio

URL_GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
URL_PREVISION = "https://api.open-meteo.com/v1/forecast"

