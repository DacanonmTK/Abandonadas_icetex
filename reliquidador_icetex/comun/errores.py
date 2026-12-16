"""Dos tipos de falla (plan §6): de negocio (un insumo inválido) y de sistema (archivo, disco)."""


class ErrorNegocio(Exception):
    """El insumo no sirve: se bloquea con un mensaje en español que dice qué hacer (INSUMO_BLOQUEADO)."""


class ErrorSistema(Exception):
    """Archivo inaccesible, sin espacio, etc.: se detiene la corrida con un mensaje claro (CORRIDA_FALLIDA)."""
