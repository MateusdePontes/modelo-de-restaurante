# Raiz | Modelo de site para restaurante

Modelo de site para o **Raiz**, um restaurante fictício de cozinha brasileira contemporânea. O projeto usa Python (Flask), HTML, CSS e JavaScript.

> O Raiz não existe. Nomes, endereço, preços e dados são exemplos.

## O que tem no site

- **Página inicial:** apresentação do restaurante, mais vendidos da semana e cardápio com preços, nas cores padrão (amarelo e preto).
- **Clientes fiéis (programa Fiel):** página toda em verde, com os níveis Broto, Raiz e Árvore, cadastro com e-mail, login e área do cliente com pontos e nível.
- **Tema claro e escuro:** botão ◐ no topo. A escolha fica salva no navegador, e na primeira visita o site segue o tema do aparelho.
- **Versão para celular:** o layout se adapta a telas pequenas, e as imagens nunca passam da largura da tela.

## Níveis do programa Fiel

| Nível | Pontos | Vantagens |
|---|---|---|
| Broto | 0 a 499 | Sobremesa no aniversário |
| Raiz | 500 a 1.999 | 5% de cashback, 10% de desconto em pratos selecionados e prioridade nas reservas |
| Árvore | 2.000 ou mais | 10% de cashback, 20% de desconto em pratos selecionados e mesa garantida |

Regra: 1 ponto a cada R$ 1 gasto, em qualquer canal.

## Como rodar

Você precisa do [Python 3](https://www.python.org/downloads/) instalado.

```
python -m venv .venv
```

Ative o ambiente virtual:

```
.venv\Scripts\activate
```

No Mac ou Linux, use `source .venv/bin/activate`. No PowerShell do Windows, se aparecer erro de execução de scripts, rode antes `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Instale as dependências e inicie o site:

```
pip install -r requirements.txt
python app.py
```

Abra `http://127.0.0.1:5000` no navegador. O banco `raiz.db` é criado sozinho na primeira execução. Para parar o servidor, aperte `Ctrl+C`.

## Estrutura

```
├── app.py                  servidor Flask, rotas, banco e segurança
├── requirements.txt        dependências do projeto
├── templates/
│   ├── base.html           topo, menu e rodapé de todas as páginas
│   ├── index.html          página inicial
│   └── fiel.html           página dos clientes fiéis
├── static/
│   ├── style.css           cores, tema escuro e layout para celular
│   ├── app.js              botão de tema claro e escuro
│   └── logo.svg            logotipo
├── Raiz_ mapa do restaurante.html
└── Raiz_ mapa do restaurante fictício.pdf
```

Os dois últimos arquivos são o mapa mental que originou o projeto.

## Segurança do cadastro e do login

- Senhas guardadas apenas como hash, nunca em texto puro.
- Consultas ao banco com parâmetros, contra SQL injection.
- Token CSRF em todos os formulários.
- Validação de nome, e-mail e senha (10 a 128 caracteres) no servidor.
- Limite de 5 tentativas a cada 5 minutos por IP no cadastro e no login.
- Mensagens genéricas de erro, para não revelar quais e-mails já têm conta.
- Cookie de sessão com `HttpOnly` e `SameSite`, recriado a cada login.
- Cabeçalhos de segurança, incluindo Content Security Policy.

## Publicando de verdade

O modo de desenvolvimento é só para testes. Em um servidor real:

1. Defina a variável de ambiente `SECRET_KEY` com um valor longo e aleatório.
2. Defina `RAIZ_ENV=production`, que ativa o cookie seguro e o cabeçalho HSTS.
3. Use HTTPS e um servidor de produção, como Gunicorn (Linux) ou Waitress (Windows), no lugar de `python app.py`.

## O que ainda não tem

- Acúmulo de pontos por compra (hoje todo cliente começa com 0 pontos).
- Confirmação de e-mail e recuperação de senha.
- Limite de tentativas compartilhado entre vários servidores (hoje fica na memória de um só).
- Fotos dos pratos: basta colocar as imagens na pasta `static`.
