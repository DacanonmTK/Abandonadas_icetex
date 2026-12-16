"""Textos para el analista (RG-007): en español y con qué hacer. El detalle técnico va al registro."""

FALTA_COLUMNA = "Falta la columna {col} en el Excel de cuentas. Agréguela con ese nombre y vuelva a cargarlo"
COLUMNAS_NO_ENCONTRADAS = ("No se encontró la fila de encabezados (debe empezar con 'Fecha Traslado'). "
                           "Revise que sea el Excel de cuentas")
ARCHIVO_ABIERTO = "No se pudo leer {nombre}. Cierre el archivo en Excel o verifique la ruta y vuelva a cargarlo"
TASAS_SIN_VALOR = ("El archivo de tasas no trae valores calculados. Ábralo en Excel, guárdelo y vuelva a "
                   "cargarlo")
SIN_TABLAS = "El archivo de tasas no trae hojas con tabla de tasas (nombre como 2-19). Revise el archivo"
SIN_CUENTAS_ARCHIVO = "No hay cuentas para el archivo VA: no se generó. Revise los rechazos y las cuentas sin tasa"
FALLA_SISTEMA = "No se pudo completar la corrida ({detalle}). Revise la carpeta y el espacio y vuelva a intentar"
FALLA_INESPERADA = "La corrida se detuvo por un error inesperado. Avise a soporte; el detalle quedó en la carpeta logs"
EXISTE_VA = "Ya existe {nombre} en la carpeta de salida. ¿Desea reemplazarlo? El anterior se conserva con otro nombre"
ELIJA_MES = "Elija el mes del periodo"
AVISO_CONTRATO_NINGUNA = ("Ninguna de las {con} filas trae un CONTRATO de {largo} dígitos, que es lo que corresponde a {proceso}. "
                         "¿Eligió el proceso correcto? Si no, vuelva al paso 1 y corríjalo")
AVISO_CONTRATO_ALGUNAS = ("{malas} de {con} filas no traen un CONTRATO de {largo} dígitos, que es lo que corresponde a {proceso} "
                          "(la primera es la fila {primera}). Revise el insumo o el proceso elegido")
ELIJA_PROCESO = "Elija el proceso: Abandonadas o Inactivas"
FALTA_CONSECUTIVO = "Ingrese el consecutivo (número entre 1 y 99999)"

# Qué hacer por validación (R-1.1.5)
QUE_HACER = {
    "V-01": "Solo se reliquidan cuentas corrientes (1) y de ahorros (2); excluya la cuenta",
    "V-02": "Escriba el MAE-SUBPRODU como número",
    "V-03": "No hay tabla de tasas para la llave {llave}: cárguela o excluya la cuenta",
    "V-04": "Escriba el MAE-SALDO-DISPUE como número",
    "V-05": "El saldo debe ser mayor o igual a 0 y de máximo 12 dígitos enteros",
    "V-06": "MAE-CENTRO-ALTA debe tener de 1 a 4 dígitos",
    "V-07": "La cuenta debe tener 9 dígitos, sin otros caracteres",
    "V-08": "Escriba el Interes Acumulado como número o déjelo vacío",
    "V-09": "El Interes Acumulado debe ser mayor o igual a 0 y de máximo 12 dígitos enteros",
    "V-10": "Complete el CONTRATO o elimine la fila",
}
