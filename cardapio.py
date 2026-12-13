import os

STATIC_IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "img")
ROTULOS = {"vegetariano": "Vegetariano", "sem-gluten": "Sem glúten", "infantil": "Porção infantil"}

PRATOS = {
    "Entradas": [
        ("Pastel de angu com queijo", 28, "pastel-de-angu", ["vegetariano", "infantil"]),
        ("Bolinho de feijoada", 32, "bolinho-de-feijoada", []),
    ],
    "Pratos": [
        ("Moqueca de peixe branco", 89, "moqueca-de-peixe-branco", ["sem-gluten"]),
        ("Feijoada da casa", 74, "feijoada-da-casa", ["sem-gluten", "infantil"]),
        ("Baião de dois com carne de sol", 68, "baiao-de-dois", ["sem-gluten", "infantil"]),
        ("Risoto de abóbora com camarão", 82, "risoto-de-abobora", ["sem-gluten"]),
    ],
    "Sobremesas": [
        ("Pudim de leite", 24, "pudim-de-leite", ["vegetariano", "sem-gluten", "infantil"]),
        ("Brigadeiro de pistache", 26, "brigadeiro-de-pistache", ["vegetariano", "sem-gluten"]),
    ],
    "Bebidas": [
        ("Caipirinha", 28, "caipirinha", ["vegetariano", "sem-gluten"]),
        ("Suco natural", 14, "suco-natural", ["vegetariano", "sem-gluten"]),
        ("Cerveja artesanal", 22, "cerveja-artesanal", ["vegetariano"]),
    ],
}


def foto(slug):
    for ext in ("jpg", "jpeg", "png", "webp"):
        if os.path.exists(os.path.join(STATIC_IMG, slug + "." + ext)):
            return "img/%s.%s" % (slug, ext)
    return "img/prato.svg"


def cardapio():
    return {
        categoria: [
            {
                "nome": nome,
                "preco": preco,
                "tags": " ".join(tags),
                "rotulos": [ROTULOS[t] for t in tags],
                "foto": foto(slug),
            }
            for nome, preco, slug, tags in itens
        ]
        for categoria, itens in PRATOS.items()
    }
