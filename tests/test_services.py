from services import detect_source, detect_type, detect_year


def test_detect_year():
    text = "Recibo de pago emitido en 2022 y cobro final 2024"
    assert detect_year(text) == "2024"


def test_detect_type_transferencia():
    text = "Comprobante de transferencia bancaria y abono exitoso"
    assert detect_type(text) == "transferencia"


def test_detect_source_bank():
    text = "Banco Santander comprobante de depósito"
    assert detect_source(text) == "Banco"
