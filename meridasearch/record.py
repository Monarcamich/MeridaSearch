"""One settlement row from the Correos de México catalog."""


class PostalRecord:
    __slots__ = (
        "idx",
        "codigo",
        "codigo_int",
        "asentamiento",
        "tipo",
        "municipio",
        "estado",
        "ciudad",
        "zona",
        "name_key",
        "muni_key",
    )

    def __init__(
        self,
        idx,
        codigo,
        asentamiento,
        tipo,
        municipio,
        estado,
        ciudad,
        zona,
        name_key,
        muni_key,
    ):
        self.idx = idx
        self.codigo = codigo
        self.codigo_int = int(codigo)
        self.asentamiento = asentamiento
        self.tipo = tipo
        self.municipio = municipio
        self.estado = estado
        self.ciudad = ciudad
        self.zona = zona
        self.name_key = name_key
        self.muni_key = muni_key


def format_record(record):
    city = f", {record.ciudad}" if record.ciudad else ""
    tipo = f" ({record.tipo})" if record.tipo else ""
    zone = f" [{record.zona}]" if record.zona else ""
    return (
        f"{record.codigo}  {record.asentamiento}{tipo}"
        f"  —  {record.municipio}, {record.estado}{city}{zone}"
    )
