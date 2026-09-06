"""La orquestación no ata todos los trabajos a un proveedor transitorio."""

from herramientas.conectar_proveedores import ESCALONES


def test_el_escalonamiento_conserva_respaldo_entre_proveedores():
    for capacidad, tipo, candidatos in ESCALONES:
        assert capacidad in {"conversar", "programar"}
        assert tipo in {"*", "liviano", "pesado", "pruebas"}
        assert len({proveedor for proveedor, _modelo, _prioridad in candidatos}) > 1
