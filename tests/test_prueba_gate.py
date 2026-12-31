# Falla a propósito: prueba que la protección de main bloquea el merge. No mergear.
def test_falla_a_proposito():
    assert False, "PR de prueba del gate: debe quedar bloqueado"
