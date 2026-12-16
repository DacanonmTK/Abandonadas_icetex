from reliquidador_icetex.comun.config import cargar_config, asegurar_local, Config, RUTA_LOCAL


def test_RG_011_config_ausente_usa_defaults(tmp_path):
    conf, avisos = cargar_config(tmp_path / "no_existe.ini")
    assert str(conf.carpeta_local) == RUTA_LOCAL and avisos == []


def test_RG_011_config_parcial_usa_default(tmp_path):
    ini = tmp_path / "config.ini"
    ini.write_text("[rutas]\n", encoding="utf-8")
    conf, _ = cargar_config(ini)
    assert str(conf.carpeta_local) == RUTA_LOCAL


def test_RG_011_config_lee_la_ruta(tmp_path):
    ini = tmp_path / "config.ini"
    ini.write_text(f"[rutas]\ncarpeta_local = {tmp_path / 'x'}\n", encoding="utf-8")
    conf, avisos = cargar_config(ini)
    assert conf.carpeta_local == tmp_path / "x" and not avisos


def test_RG_011_config_danada_avisa(tmp_path):
    ini = tmp_path / "config.ini"
    ini.write_bytes(b"\xff\xfe\x00basura [[[")
    conf, avisos = cargar_config(ini)
    assert str(conf.carpeta_local) == RUTA_LOCAL and avisos


def test_RG_011_carpeta_sin_permiso_usa_alterna(tmp_path):
    archivo = tmp_path / "es_un_archivo"
    archivo.write_text("x")
    conf, aviso = asegurar_local(Config(archivo / "no"), alterna=tmp_path / "alterna")
    assert conf.carpeta_local == tmp_path / "alterna" and aviso
    assert (conf.salida).is_dir() and conf.logs.is_dir()
