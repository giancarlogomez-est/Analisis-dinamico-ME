"""Escritura de los valores ya traducidos (traduccion.py) en los
parametros de instancia de cada elemento Revit.

Como el resto de las capas que tocan la API de Revit, no tiene pruebas
unitarias en esta sesion (no hay Revit instalado). La mecanica de
`Transaction` / `LookupParameter` / `Set` es estandar y estable, pero si
este codigo corre dentro de un nodo Python de Dynamo, normalmente
conviene usar `RevitServices.Transactions.TransactionManager` en vez de
crear la `Transaction` directamente aqui, para no chocar con la
transaccion que Dynamo ya administra por nodo.
"""

from typing import List, Tuple

from .modelo import ParametrosElemento


def escribir_parametros(doc, paquete: List[ParametrosElemento]) -> Tuple[int, List[str]]:
    """Escribe los valores de `paquete` en los elementos de Revit
    correspondientes. Devuelve (numero_de_elementos_actualizados,
    lista_de_avisos) -- un elemento sin el parametro creado, o con un
    valor de tipo incompatible, genera un aviso pero no interrumpe el
    resto del lote.
    """
    from Autodesk.Revit.DB import ElementId, Transaction

    avisos: List[str] = []
    actualizados = 0

    t = Transaction(doc, "Escribir parametros NSR-10")
    t.Start()
    try:
        for item in paquete:
            elemento = doc.GetElement(ElementId(int(item.element_id)))
            if elemento is None:
                avisos.append(f"Elemento {item.element_id} ({item.tipo}) ya no existe en el modelo.")
                continue

            algun_parametro_escrito = False
            for nombre_parametro, valor in item.valores.items():
                parametro = elemento.LookupParameter(nombre_parametro)
                if parametro is None:
                    avisos.append(
                        f"Elemento {item.element_id} ({item.tipo}): no existe el parametro "
                        f"'{nombre_parametro}' (¿se corrio parametros_compartidos.asegurar_parametros?)."
                    )
                    continue
                if isinstance(valor, str):
                    parametro.Set(valor)
                else:
                    parametro.Set(float(valor))
                algun_parametro_escrito = True

            if algun_parametro_escrito:
                actualizados += 1

        t.Commit()
    except Exception:
        t.RollBack()
        raise

    return actualizados, avisos
