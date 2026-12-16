# Raiz | Modelo de site para restaurante

Modelo de site para o **Raiz**, um restaurante fictício de cozinha brasileira contemporânea. O projeto usa Python (Flask), SQLite, HTML, CSS e JavaScript.

> O Raiz não existe. Nomes, endereço, preços, pontos, bônus e dados são exemplos.

## Páginas do site

| Endereço | Quem acessa | O que tem |
|---|---|---|
| `/` | Todos | Apresentação, mais vendidos da semana e cardápio com fotos e filtros |
| `/fiel` | Todos | Programa Fiel: níveis, cadastro, login e área do cliente com pontos e barra de progresso |
| `/ajuda` | Todos | Central de ajuda com perguntas frequentes para clientes e motoboys |
| `/entregador` | Entregadores cadastrados | Login por celular, pedidos prontos, botões de status, ganhos, contato e troca de senha |
| `/admin/pontos` | Dono | Lança os pontos de uma compra para um cliente |
| `/admin/entregas` | Dono | Cadastra entregadores e lança pedidos prontos |

As páginas `/entregador` e `/admin/...` não têm link no menu de propósito.

## O que tem no site

- **Cardápio com fotos e filtros:** vegetariano, sem glúten e porção infantil. Sem foto, o prato mostra um desenho padrão.
- **Programa Fiel:** níveis Broto, Raiz e Árvore, cadastro com e-mail, login e barra de progresso até o próximo nível.
- **Acúmulo de pontos:** o dono informa o e-mail e o valor da compra, e cada R$ 1 vale 1 ponto. O nível sobe sozinho, e o cliente recebe um aviso quando isso acontece (na caixa de avisos de `/reservas`).
- **Histórico de compras:** a área Fiel lista as 50 compras mais recentes, com data, valor e pontos.
- **Estorno:** em `/admin/pontos`, o dono desfaz um lançamento errado. Os pontos saem, o registro fica (marcado como estornado) e o cliente recebe um aviso.
- **Página dos motoboys:** pedidos prontos com bairro, distância e valor da corrida, e botões de status (aceito, retirado, a caminho e entregue). O endereço do cliente só aparece depois que o pedido é aceito, com link para o mapa.
- **Ganhos dos entregadores:** total de hoje e da semana, com bônus por horário de pico.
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

## Criando a conta do dono

Nenhum cadastro pelo site vira administrador. Para isso:

1. Rode `python app.py` uma vez, para o banco ser criado, e pare com `Ctrl+C`.
2. Crie seu cadastro normal em `/fiel`.
3. Rode, com o seu e-mail:

```
python tornar_admin.py seuemail@exemplo.com
```

4. Ligue o servidor de novo e entre com essa conta. Agora `/admin/pontos` e `/admin/entregas` funcionam. Para quem não é o dono, essas páginas aparecem como "não encontrada".

## Testando a página dos motoboys

1. Como dono, abra `/admin/entregas`, cadastre um entregador (nome, celular com DDD e senha de 10 caracteres ou mais) e lance um pedido pronto.
2. Em uma janela anônima, abra `/entregador` e entre com o celular e a senha do entregador.
3. Aceite o pedido e aperte os botões até a entrega. O ganho do dia e da semana sobe no final.

## Configurações do projeto

**Fotos dos pratos:** salve as imagens em `static/img/`, em `.jpg`, `.png` ou `.webp`, com o nome do prato. Sem a foto, aparece o desenho `prato.svg`.

```
pastel-de-angu          bolinho-de-feijoada
moqueca-de-peixe-branco feijoada-da-casa
baiao-de-dois           risoto-de-abobora
pudim-de-leite          brigadeiro-de-pistache
caipirinha              suco-natural
cerveja-artesanal
```

**Filtros do cardápio:** os pratos e as etiquetas (vegetariano, sem glúten, porção infantil) ficam em `cardapio.py`. São dados de exemplo, não use para decisões reais sobre alergia.

**Bônus e contatos dos motoboys:** ficam no topo do `entregas.py`.

```python
PICOS = [(12, 14), (19, 22)]
BONUS_PICO_CENTAVOS = 200
CONTATO_COZINHA = ""
CONTATO_GERENCIA = ""
```

O bônus é em centavos, então `200` é R$ 2,00. Os botões de contato ficam desativados até você escrever um número com DDD entre as aspas, por exemplo `"21999990000"`.

## Estrutura

```
├── app.py                  servidor Flask: clientes, Fiel, pontos, segurança e rotas principais
├── cardapio.py             pratos, etiquetas dos filtros e escolha das fotos
├── entregas.py             pedidos, entregadores, status, ganhos, bônus e contatos
├── tornar_admin.py         transforma um cadastro em conta de dono
├── requirements.txt        dependências do projeto
├── templates/
│   ├── base.html           topo, menu e rodapé de todas as páginas
│   ├── index.html          página inicial e cardápio
│   ├── fiel.html           programa Fiel e área do cliente
│   ├── ajuda.html          central de ajuda
│   ├── admin_pontos.html   tela do dono para lançar pontos
│   ├── admin_entregas.html tela do dono para entregadores e pedidos
│   └── entregador.html     página dos motoboys
├── static/
│   ├── style.css           cores, tema escuro e layout para celular
│   ├── app.js              tema claro e escuro e filtros do cardápio
│   ├── logo.svg            logotipo
│   └── img/                fotos dos pratos e desenho padrão
├── Raiz_ mapa do restaurante.html
└── Raiz_ mapa do restaurante fictício.pdf
```

Os dois últimos arquivos são o mapa mental que originou o projeto.

## Segurança

- Senhas de clientes e entregadores guardadas apenas como hash, nunca em texto puro.
- Consultas ao banco com parâmetros, contra SQL injection.
- Token CSRF em todos os formulários.
- Validação de todos os campos no servidor, mesmo que o navegador deixe passar.
- Limite de tentativas por IP no cadastro, nos logins e na troca de senha.
- Mensagens genéricas de erro, para não revelar quais e-mails ou celulares têm conta.
- Cookie de sessão com `HttpOnly` e `SameSite`, recriado a cada login e a cada troca de senha.
- Cabeçalhos de segurança, incluindo Content Security Policy.
- Áreas do dono protegidas: só quem recebeu o papel de administrador pelo `tornar_admin.py` entra.
- Pedidos dos motoboys protegidos no servidor: dois entregadores não pegam o mesmo pedido, ninguém pula etapa, mexe no pedido de outro nem avança duas vezes com um clique duplo.

## Publicando de verdade

O modo de desenvolvimento é só para testes. Em um servidor real:

1. Defina a variável de ambiente `SECRET_KEY` com um valor longo e aleatório.
2. Defina `RAIZ_ENV=production`, que ativa o cookie seguro e o cabeçalho HSTS.
3. Use HTTPS e um servidor de produção, como Gunicorn (Linux) ou Waitress (Windows), no lugar de `python app.py`.
4. Não envie o `raiz.db` ao GitHub: ele guarda dados dos clientes e já está no `.gitignore`.

## O que ainda não tem

- Pedido online: hoje os pedidos prontos são lançados pelo dono.
- Reservas de mesa.
- Confirmação de e-mail e recuperação de senha dos clientes (o entregador já troca a própria senha).
- Painel completo do dono, com estoque e relatórios.
- Limite de tentativas compartilhado entre vários servidores (hoje fica na memória de um só).
