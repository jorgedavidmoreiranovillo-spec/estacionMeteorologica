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

#normalizacion y consulta a la api

def normaliza_ciudades(texto, ciudades_existentes):
    """
    limpia una cadena con nombres separados por comas y devuelve nuevas ciudades

    entrada: cadena de texto introducida por el usuario y una lista de ciudades ya existentes

    salida: lista de nombres nuevos en minusculas, sin espacios y sin duplicados"""

    existentes_minusculas = []
    for ciudad in ciudades_existentes:
        existentes_minusculas.append(ciudad.strip().lower())

    nuevas_limpias = []
    trozos = texto.split(",")

    for trozo in trozos:
        limpio = trozo.strip().lower()
        if limpio != "" and limpio not in existentes_minusculas and limpio not in nuevas_limpias:
            nuevas_limpias.append(limpio)
            
        return nuevas_limpias
    
def buscar_ciudad (nombre):
    """busca una ciudad en el servicio de openmeteo
    
    entrada: nombre de la ciudad a buscar
    devuelve:diccionario con coincidencias o none si no hay resultados"""
    
    parametros = {"name": nombre, "count": 1, "language": "es"}
    
    try:
        respuesta = requests.get(URL_GEOCODING, params=parametros, timeout=10)
    except requests.exceptions.RequestException:
        return None
    
    datos = respuesta.json()
    resultados = datos.get("results")
    
    if not resultados:
        return None
    return resultados[0]

def descargar_prevision(latitud, longitud):
    """
    descarga la prevision de open meteo
    
    entrada: latitud y longitud de la ciudad
    salida: directorio JSON de la respuesta o none si hay error"""
    parametros = {
        "latitude": latitud,
        "longitude": longitud,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_sum",
        "timezone": "auto",
        "forecast_days": DIAS_PREVISION,
    }

    try:
        respuesta = requests.get(URL_PREVISION, params=parametros, timeout=10)
    except requests.exceptions.RequestException:
        return None

    if respuesta.status_code != 200:
        return None

    datos = respuesta.json()
    if "daily" not in datos:
        return None

    return datos

#transformacion a ficha propia

def formatear_fecha(fecha_iso):
    """
    convierte una fecha en formato ISO a formato dd/mm/yyyy

    entrada: fecha en formato ISO
    salida: fecha en formato dd/mm/yyyy"""
    partes = fecha_iso.split("-")
    if len(partes) != 3:
        return fecha_iso
    anio = partes[0]
    mes = partes[1]
    dia = partes[2]
    return dia + "/" + mes + "/" + anio
       
def construir_ficha(ciudad, prevision):
    """construye una ficha de datos meteorológicos para una ciudad específica
    entrada: diccionario devuelto por buscar_ciudad y diccionario devuelto por descargar_prevision
    
    salida: ficha con la información de la ciudad y la previsión diaria"""
    lat_redondeada = round(ciudad["latitude"], 2)
    lon_redondeada = round(ciudad["longitude"], 2)

    daily = prevision["daily"]
    fechas = daily["time"]
    codigos = daily["weather_code"]
    maximas = daily["temperature_2m_max"]
    minimas = daily["temperature_2m_min"]
    lluvias = daily["precipitation_sum"]

    dias = []
    for i in range(len(fechas)):
        codigo = codigos[i]
        registro_dia = {
            "fecha": formatear_fecha(fechas[i]),
            "tmax": maximas[i],
            "tmin": minimas[i],
            "lluvia": lluvias[i],
            "tiempo": DESCRIPCION_TIEMPO.get(codigo, "Sin descripción"),
        }
        dias.append(registro_dia)

    ficha = {
        "nombre": ciudad["name"],
        "pais": ciudad.get("country", "Desconocido"),
        "region": ciudad.get("admin1", ""),
        "coordenadas": (lat_redondeada, lon_redondeada),
        "dias": dias,
    }
    return ficha

#funciones de calculo y analisis sobre fichas

def temperatura_media(ficha):
    """calcula la media semanal de las temperaturas medias diarias
    entrada: ficha de ciudad
    
    salida: temperatura media 
    """
    dias = ficha["dias"]
    if len(dias) == 0:
        return 0.0

    suma_medias = 0.0
    for dia in dias:
        media_dia = (dia["tmax"] + dia["tmin"]) / 2
        suma_medias += media_dia

    return round(suma_medias / len(dias), 1)

def extremos_semana(ficha):
    """obtiene la temp min y max de la semana
    entrada: ficha de una ciudad
    
    salida:tupla (minima, maxima)"""
    dias = ficha["dias"]
    if len(dias) == 0:
        return (None, None)

    minima_semana = dias[0]["tmin"]
    maxima_semana = dias[0]["tmax"]

    for dia in dias:
        if dia["tmin"] < minima_semana:
            minima_semana = dia["tmin"]
        if dia["tmax"] > maxima_semana:
            maxima_semana = dia["tmax"]

    return (minima_semana, maxima_semana)

def lluvia_total(ficha):
    """suma la precipitacion acumulada durante toda la semana
    entrada: ficha de la ciudad
    
    salida: lluvia total en mm """
    acumulado = 0.0
    for dia in ficha["dias"]:
        acumulado += dia["lluvia"]

    return round(acumulado, 1)

def dia_mas_lluvioso(ficha):
    """idenifica el dia de mayor preciitacion registrada
    entrada: ficha de una ciudad
    
    salida:tupla (fecha, lluvia_mm)"""
    dias = ficha["dias"]
    if len(dias) == 0:
        return (None, 0.0)

    mejor_fecha = dias[0]["fecha"]
    mayor_lluvia = dias[0]["lluvia"]

    for dia in dias:
        if dia["lluvia"] > mayor_lluvia:
            mayor_lluvia = dia["lluvia"]
            mejor_fecha = dia["fecha"]

    return (mejor_fecha, mayor_lluvia)

def agrupar_por_tiempo(ficha):
    """agrupa las fechas de la semana segun la descripcion del tiempo
    
    entrada: ficha de una ciudad
    
    salida: diccionario{descripcion: fechas}"""
    agrupacion = {}
    for dia in ficha["dias"]:
        descripcion = dia["tiempo"]
        fecha = dia["fecha"]
        if descripcion not in agrupacion:
            agrupacion[descripcion] = []
        agrupacion[descripcion].append(fecha)

    return agrupacion

def clave_temperatura_media(ficha):
    return temperatura_media(ficha)

def ranking(ciudades):
    """devuelve una lista de fichas ordenada de mayor a menor temp media
    
    entrada: lista original de fichas
    
    salida: nueva lista ordenada sin modificar la original"""
    return sorted(ciudades, key=clave_temperatura_media, reverse=True)

def buscar_dias(ficha, texto):
    """solicita fragmento por teclado y busca coincidencias en la descripcion
    
    entrada: ficha de referencia y mensaje mostrado al pedir el texto por teclado
    
    salida: tupla (hay_resultados, lista_de_dias_coincidentes)"""
    
    fragmento = input(texto).strip().lower()
    coincidencias = []

    if fragmento != "":
        for dia in ficha["dias"]:
            if fragmento in dia["tiempo"].lower():
                coincidencias.append(dia)

    hay_resultados = len(coincidencias) > 0
    return (hay_resultados, coincidencias)

#visualizacion con matplotlib

def color_temperatura(temperatura):
    """devuelve un color de matplotlib segun el valor de temperatura
    entrada: temp en º celsius
    
    salida: nombre del color para matplotlib"""
    if temperatura >= 30:
        return "red"
    elif temperatura >= 20:
        return "orange"
    elif temperatura >= 10:
        return "green"
    else:
        return "deepskyblue"
    
def grafico_comparativo(ciudades):
    """genera y guarda el grafico de barras de temp media por ciudad
    
    entrada: lista de fichas de ciudades
    
    salida: none
    """
    ordenadas = ranking(ciudades)
    nombres = []
    medias = []
    colores = []

    for ficha in ordenadas:
        media = temperatura_media(ficha)
        nombres.append(ficha["nombre"])
        medias.append(media)
        colores.append(color_temperatura(media))

    plt.figure(figsize=(9, 5))
    plt.bar(nombres, medias, color=colores)
    plt.title("Temperatura media de la semana por ciudad")
    plt.ylabel("Temperatura media (°C)")
    plt.xlabel("Ciudad")
    plt.xticks(rotation=20)
    plt.tight_layout()
    plt.savefig("comparativa.png")
    
def grafico_detalle(ficha):
    """genera y guarda el grafico de temps y lluvia para la ciudad lider
    
    entrada: ficha de la ciudad que encabezael ranking
    
    salida: none"""
    fechas_cortas = []
    tmax_valores = []
    tmin_valores = []
    lluvia_valores = []

    for dia in ficha["dias"]:
        fechas_cortas.append(dia["fecha"][:5])
        tmax_valores.append(dia["tmax"])
        tmin_valores.append(dia["tmin"])
        lluvia_valores.append(dia["lluvia"])

    latitud, longitud = ficha["coordenadas"]
    nombre = ficha["nombre"]
    region = ficha["region"]
    pais = ficha["pais"]

    if region != "":
        ubicacion = nombre + " (" + region + ", " + pais + ")"
    else:
        ubicacion = nombre + " (" + pais + ")"

    titulo = ubicacion + " · " + str(latitud) + ", " + str(longitud)

    fig, ax_temp = plt.subplots(figsize=(9, 5))
    linea_max, = ax_temp.plot(fechas_cortas, tmax_valores, color="red", marker="o", label="Máxima")
    linea_min, = ax_temp.plot(fechas_cortas, tmin_valores, color="blue", marker="o", label="Mínima")
    ax_temp.set_ylabel("Temperatura (°C)")
    ax_temp.set_xlabel("Fecha")

    ax_lluvia = ax_temp.twinx()
    barras_lluvia = ax_lluvia.bar(
        fechas_cortas,
        lluvia_valores,
        color="deepskyblue",
        alpha=0.35,
        label="Lluvia (mm)",
    )
    ax_lluvia.set_ylabel("Lluvia (mm)")

    manejadores = [linea_max, linea_min, barras_lluvia]
    etiquetas = ["Máxima", "Mínima", "Lluvia (mm)"]
    ax_temp.legend(manejadores, etiquetas, loc="best")

    plt.title(titulo)
    plt.tight_layout()

    nombre_archivo = "detalle_" + nombre.lower().replace(" ", "_") + ".png"
    plt.savefig(nombre_archivo)
    
#informe por consola y programa principal

def mostrar_informe(ciudades, no_encontradas):
    """imprime el informe completo por consola y ejecuta la busqueda de dias
    
    entrada: fichas obtenidas correctamente y nombres de ciudades sin datos disponibles
    
    salida: ranking ordenado de ciudades"""
    for nombre_fallido in no_encontradas:
        print("AVISO: no se ha podido obtener la previsión de '" + nombre_fallido + "'")

    if len(ciudades) == 0:
        print("ERROR: no se ha podido obtener ninguna ciudad para generar el informe.")
        return []

    ordenadas = ranking(ciudades)

    print("\nRanking por temperatura media de la semana")
    posicion = 1
    for ficha in ordenadas:
        media = temperatura_media(ficha)
        min_sem, max_sem = extremos_semana(ficha)
        lluvia_sem = lluvia_total(ficha)

        col_cabecera = (str(posicion) + ". " + ficha["nombre"]).ljust(28)
        col_media = ("media " + str(media) + " °C").ljust(16)
        col_min = ("mín " + str(min_sem)).ljust(11)
        col_max = ("máx " + str(max_sem)).ljust(11)
        col_lluvia = ("lluvia " + str(lluvia_sem) + " mm")

        print(col_cabecera + col_media + col_min + col_max + col_lluvia)
        posicion += 1

    lider = ordenadas[0]
    hay_dias, dias_encontrados = buscar_dias(
        lider,
        "\nintroduce un fragmento de descripción del tiempo para buscar en " + lider["nombre"] + ": ",
    )
    
    if hay_dias:
        print("Días encontrados en " + lider["nombre"] + " (" + str(len(dias_encontrados)) + "):")
        for dia_hallado in dias_encontrados:
            print(" - " + dia_hallado["fecha"] + ": " + dia_hallado["tiempo"])
    else:
        print("AVISO: no se han encontrado días con ese criterio en " + lider["nombre"] + ".")

    mas_calida = ordenadas[0]
    mas_fria = ordenadas[-1]

    ciudad_mas_lluviosa = ordenadas[0]
    mayor_lluvia_semanal = lluvia_total(ciudad_mas_lluviosa)
    for ficha in ordenadas[1:]:
        lluvia_ficha = lluvia_total(ficha)
        if lluvia_ficha > mayor_lluvia_semanal:
            mayor_lluvia_semanal = lluvia_ficha
            ciudad_mas_lluviosa = ficha

    fecha_lluvia_max, mm_lluvia_max = dia_mas_lluvioso(ciudad_mas_lluviosa)

    print("\nResumen final")
    print("Obtenidas: " + str(len(ordenadas)) + " | No encontradas: " + str(no_encontradas))
    print(
        "Más cálida: "
        + mas_calida["nombre"]
        + " ("
        + str(temperatura_media(mas_calida))
        + " °C) | Más fría: "
        + mas_fria["nombre"]
        + " ("
        + str(temperatura_media(mas_fria))
        + " °C)"
    )
    print(
        "Más lluviosa: "
        + ciudad_mas_lluviosa["nombre"]
        + " ("
        + str(mayor_lluvia_semanal)
        + " mm) | Día más lluvioso: "
        + str(fecha_lluvia_max)
        + " ("
        + str(mm_lluvia_max)
        + " mm)"
    )

    grupos = agrupar_por_tiempo(lider)
    for descripcion, lista_fechas in grupos.items():
        print(descripcion + ": " + ", ".join(lista_fechas))

    return ordenadas

def main():
    """gestiona la lectura de ciudades, consulta a la API, informe y graficos"""
    
    lista_consulta = []
    for ciudad_base in CIUDADES_INICIALES:
        if len(lista_consulta) < MAX_CIUDADES:
            lista_consulta.append(ciudad_base)

    entrada_extra = input("Introduce ciudades adicionales separadas por comas (o deja vacío): ")
    
    adicionales = normalizar_ciudades(entrada_extra, lista_consulta)

    for ciudad_nueva in adicionales:
        if len(lista_consulta) < MAX_CIUDADES:
            lista_consulta.append(ciudad_nueva)

    ciudades = []
    no_encontradas = []

    for nombre_ciudad in lista_consulta:
        datos_ciudad = buscar_ciudad(nombre_ciudad)
        if datos_ciudad is None:
            no_encontradas.append(nombre_ciudad)
            continue

        datos_prevision = descargar_prevision(
            datos_ciudad["latitude"],
            datos_ciudad["longitude"],
        )
        if datos_prevision is None:
            no_encontradas.append(nombre_ciudad)
            continue

        ficha = construir_ficha(datos_ciudad, datos_prevision)
        ciudades.append(ficha)

    ordenadas = mostrar_informe(ciudades, no_encontradas)

    if len(ordenadas) > 0:
        grafico_comparativo(ordenadas)
        grafico_detalle(ordenadas[0])
        plt.show()


if __name__ == "__main__":
    main()