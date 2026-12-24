#!/usr/bin/env python3
"""Decide qué mensajes se pueden contestar solos. Ante cualquier duda: ESPERA.

Uso: python3 -I piloto.py config.json chats.json
No se conecta a internet ni envía nada: solo decide e imprime JSON.
"""
import json
import math
import re
import sys
import unicodedata

MAX_POR_VUELTA = 10

DISPONIBLE = re.compile(
    r"(hola )?(buen(os|as)? (dias?|tardes|noches) )?(hola )?"
    r"((aun |todavia )?(sigue|esta|lo tienes?|la tienes?|los tienes?|las tienes?) ?"
    r"(aun |todavia )?(disponibles?|a la venta)?|disponibles?|siguen disponibles?)( gracias)?")
PRECIO = re.compile(
    r"(hola )?(buen(os|as)? (dias?|tardes|noches) )?(hola )?"
    r"(cuanto (cuestan?|es|vale|valen)|(que|cual es el) precio( tienen?)?|precio|en cuanto (lo|la|los|las) (das|vendes|dejas))"
    r"( gracias)?")
OFERTA = re.compile(
    r"(hola )?(buen(os|as)? (dias?|tardes|noches) )?(hola )?"
    r"(te (doy|ofrezco)|(me )?(lo|la|los|las) (dejas|das) en|acept(as|arias)|ofrezco|doy|que tal|y en) "
    r"N( pesos| varos| mxn)?( gracias)?")


def limpio(texto):
    t = unicodedata.normalize("NFD", texto.lower())
    t = "".join(c for c in t if unicodedata.category(c) != "Mn")
    return t


def frase(texto):
    return " ".join(re.sub(r"[^\w\s]", " ", limpio(texto)).split())


def cantidades(texto):
    return [float(n.replace(",", "")) for n in re.findall(r"\d{1,3}(?:,\d{3})+(?!\d)|\d+(?:\.\d{1,2})?", texto)]


def redondea(x):
    paso = 5 if x < 200 else 10 if x < 1000 else 25 if x < 5000 else 50
    return math.ceil(x / paso - 1e-9) * paso


def pesos(x):
    return f"${x:,.0f}" if float(x).is_integer() else f"${x:,.2f}"


def decide(cfg, chat):
    """Devuelve (motivo, None) si espera, o (None, texto) si se puede contestar."""
    msg = chat.get("mensaje") or ""
    if chat.get("ultimo_de") != "comprador":
        return "el comprador no escribió al último", None
    if chat.get("duda") is not False:
        return "marcado con duda, o sin confirmar que no la hay", None
    art = (cfg.get("articulos") or {}).get(chat.get("articulo"))
    if not art:
        return "artículo sin registrar", None
    if art.get("estado") != "Publicado":
        return "el artículo no está en estado Publicado", None
    p, m = art.get("precio"), art.get("minimo")
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in (p, m)) or not 0 < m <= p:
        return "falta el precio o el mínimo, o están mal", None

    f = frase(msg)
    valores = {"articulo": chat["articulo"], "precio": pesos(p),
               "horarios": cfg.get("horarios"), "punto": cfg.get("punto")}
    if DISPONIBLE.fullmatch(f):
        clave = "disponible"
    elif PRECIO.fullmatch(f):
        clave = "precio"
    else:
        nums = cantidades(msg)
        forma = re.sub(r"\d{1,3}(?:,\d{3})+(?!\d)|\d+(?:\.\d{1,2})?", " N ", limpio(msg))
        forma = " ".join(re.sub(r"[^\w\s]", " ", forma).replace(" n ", " N ").split())
        if len(nums) != 1 or not OFERTA.fullmatch(forma):
            return "no es una pregunta simple ni una oferta clara", None
        oferta, previas = nums[0], chat.get("contraofertas")
        if not isinstance(previas, list):
            return "faltan las contraofertas anteriores", None
        if oferta < p * 0.3:
            return "oferta muy baja o cantidad confusa", None
        if m == p:
            return "precio firme", None
        if len(previas) >= 2:
            return "ya hubo dos contraofertas: sigue la última palabra", None
        contra = min(redondea(p - (p - m) * (0.25, 0.60)[len(previas)]), p)
        if oferta >= m and (oferta >= contra or (previas and oferta >= min(previas))):
            return "buena oferta: cerrar el trato lo decides tú", None
        if contra <= m or contra >= p or (previas and contra >= min(previas)):
            return "no queda margen claro para contraofertar", None
        clave, valores["precio"] = "contraoferta", pesos(contra)

    plantilla = (cfg.get("textos") or {}).get(clave)
    if not plantilla:
        return f"no hay texto aprobado para '{clave}'", None
    usados = re.findall(r"{(\w*)}", plantilla)
    if "precio" not in usados and clave != "disponible":
        return f"el texto '{clave}' no incluye {{precio}}", None
    if any(not valores.get(u) for u in usados):
        return "falta un dato del texto aprobado", None
    texto = re.sub(r"{(\w+)}", lambda x: str(valores[x.group(1)]), plantilla)
    return None, texto


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as a, open(sys.argv[2], encoding="utf-8") as b:
        cfg, chats = json.load(a), json.load(b)
    prendido, enviados, vistos, salida = cfg.get("autopilot") is True, 0, set(), []
    for c in chats:
        motivo, texto = decide(cfg, c)
        quien = (c.get("comprador"), c.get("articulo"))
        if texto and quien in vistos:
            motivo, texto = "chat repetido en esta vuelta", None
        if texto and prendido and enviados >= MAX_POR_VUELTA:
            motivo, texto = "límite de respuestas por vuelta", None
        vistos.add(quien)
        accion = "ESPERA" if not texto else "ENVIAR" if prendido else "PROPONER"
        enviados += accion == "ENVIAR"
        salida.append({"comprador": quien[0], "articulo": quien[1], "accion": accion,
                       "texto": texto, "motivo": motivo})
    print(json.dumps(salida, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
