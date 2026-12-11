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

CIUDADES_INICIALES = ["Santiago de Compostela", "Madrid", "Barcelona", "Sevilla", "Bilbao"]

DIAS_PREVISION = 7
MAX_CIUDADES = 8

DESCRIPCION_TIEMPO = {
    0: "Despejado",
    1: "Mayormente despejado",
    2:" Parcialmente nublado",
    3:"Nublado",
    45:"Niebla", 
    51:"Llovizna",
    61:"Lluvia debil",
    63:"Lluvia moderada",
    65:"Lluvia fuerte",
    80:"Chubascos",
    95:"Tormenta",
}