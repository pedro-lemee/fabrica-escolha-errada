"""Confere se um piloto novo é diferente de tudo que o canal já testou (decisão do Pedro, 22/dez).

Uso:
  python ferramentas/diversidade.py                 # mostra o catálogo e as premissas da fila que passam
  python ferramentas/diversidade.py <serie>         # confere uma premissa da fila ou um piloto pronto

Cada série tem, em estado.json, as etiquetas: gancho, ameaca, tela, cenario, relacao.
Regra: um piloto novo não pode repetir gancho, ameaça nem tela de NENHUMA série já testada,
e não pode repetir cenário nem relação de nenhum dos 3 últimos pilotos.
"""
import json
import os
import sys

RAIZ = os.path.join(os.path.dirname(__file__), "..")
SEMPRE = ("gancho", "ameaca", "tela")
RECENTES = ("cenario", "relacao")


def carregar():
    with open(os.path.join(RAIZ, "estado.json"), encoding="utf-8") as f:
        return json.load(f)


def testadas(estado):
    """Séries já testadas, do piloto mais antigo para o mais novo (ordem de publicação da Parte 1)."""
    cat = estado.get("catalogo", {})
    return sorted(cat.items(), key=lambda kv: kv[1].get("piloto", ""))


def conflitos(cand, estado, ignorar=None):
    lista = [(s, c) for s, c in testadas(estado) if s != ignorar]
    erros = []
    for s, c in lista:
        for campo in SEMPRE:
            if cand.get(campo) and cand.get(campo) == c.get(campo):
                erros.append(f"{campo} '{cand[campo]}' já testado em {s}")
    for s, c in lista[-3:]:
        for campo in RECENTES:
            if cand.get(campo) and cand.get(campo) == c.get(campo):
                erros.append(f"{campo} '{cand[campo]}' igual a um dos 3 últimos pilotos ({s})")
    erros = list(dict.fromkeys(erros))
    faltam = [c for c in SEMPRE + RECENTES if not cand.get(c)]
    if faltam:
        erros.append("faltam etiquetas: " + ", ".join(faltam))
    return erros


def achar(serie, estado):
    for p in estado.get("fila_premissas", []):
        if p["serie"] == serie:
            return p
    for p in estado.get("pilotos_prontos", []):
        if isinstance(p, dict) and p.get("serie") == serie:
            return p
    return estado.get("catalogo", {}).get(serie)


def main():
    estado = carregar()
    if len(sys.argv) > 1:
        cand = achar(sys.argv[1], estado)
        if not cand:
            sys.exit(f"{sys.argv[1]}: não está na fila, nos prontos nem no catálogo de estado.json")
        erros = conflitos(cand, estado, ignorar=sys.argv[1])
        if erros:
            print(f"REPETE — {sys.argv[1]} não serve como piloto novo:")
            for e in erros:
                print("  -", e)
            sys.exit(1)
        print(f"OK — {sys.argv[1]} testa algo novo: " + ", ".join(f"{c}={cand[c]}" for c in SEMPRE + RECENTES))
        return
    print("Já testado (do mais antigo ao mais novo):")
    for s, c in testadas(estado):
        print(f"  {s}: " + ", ".join(f"{k}={c.get(k)}" for k in SEMPRE + RECENTES))
    print("\nPilotos prontos:")
    for p in estado.get("pilotos_prontos", []):
        if isinstance(p, dict):
            e = conflitos(p, estado, ignorar=p["serie"])
            print(f"  {'OK    ' if not e else 'REPETE'} {p['serie']}" + ("" if not e else ": " + "; ".join(e)))
    print("\nFila (só as que passam, maior potencial primeiro):")
    for p in sorted(estado.get("fila_premissas", []), key=lambda p: -p.get("potencial", 0)):
        e = conflitos(p, estado)
        print(f"  {'OK    ' if not e else 'REPETE'} {p['potencial']} {p['serie']}" + ("" if not e else ": " + "; ".join(e)))


if __name__ == "__main__":
    main()
