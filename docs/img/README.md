# Raiz | Modelo de site para restaurante

Modelo de site para o **Raiz**, um restaurante fictício de cozinha brasileira contemporânea. O projeto usa Python (Flask), SQLite, HTML, CSS e JavaScript.

> O Raiz não existe. Nomes, endereço, preços, pontos, bônus e dados são exemplos.

## Capturas de tela

| Página inicial (tema escuro) | Página inicial (tema claro) |
|:---:|:---:|
| <img src="docs/img/home-escuro.png" alt="Página inicial do Raiz no tema escuro" width="440"> | <img src="docs/img/home-claro.png" alt="Página inicial do Raiz no tema claro" width="440"> |

| Cardápio com fotos e filtros | Versão para celular |
|:---:|:---:|
| <img src="docs/img/cardapio.png" alt="Cardápio em grade, com filtros e fotos dos pratos" width="440"> | <img src="docs/img/home-celular.png" alt="Página inicial em tela de celular" width="200"> |

| Programa Fiel: pontos, progresso e histórico | Reservas de mesa |
|:---:|:---:|
| <img src="docs/img/fiel-historico.png" alt="Área do cliente com pontos, barra de progresso e histórico de compras" width="440"> | <img src="docs/img/reservas.png" alt="Reserva ativa com botões para confirmar e cancelar" width="440"> |

| Mapa do salão (dono) | Ganhos do entregador |
|:---:|:---:|
| <img src="docs/img/salao.png" alt="Mapa do salão com o estado de cada mesa" width="440"> | <img src="docs/img/entregador-ganhos.png" alt="Página do entregador com ganhos do dia e da semana" width="440"> |

| Estorno de pontos (dono) |
|:---:|
| <img src="docs/img/admin-estorno.png" alt="Aviso de lançamento estornado na tela do dono" width="440"> |

## Páginas do site

| Endereço | Quem acessa | O que tem |
|---|---|---|
| `/` | Todos | Apresentação, mais vendidos da semana e cardápio com fotos e filtros |
| `/fiel` | Todos | Programa Fiel: níveis, cadastro, login e área do cliente com pontos e barra de progresso |
| `/ajuda` | Todos | Central de ajuda com perguntas frequentes para clientes e motoboys |
| `/reservas` | Clientes com cadastro | Reserva de mesa, lista de espera, avisos e cancelamento |
| `/entregador` | Entregadores cadastrados | Login por celular, pedidos prontos, botões de status, ganhos, contato e troca de senha |
| `/admin/pontos` | Dono | Lança os pontos de uma compra e estorna lançamentos errados |
| `/admin/entregas` | Dono | Cadastra entregadores e lança pedidos prontos |
| `/admin/reservas` | Dono | Reservas ativas, sinal recebido, chegada do cliente, liberação de mesa e devoluções de sinal |
| `/admin/salao` | Dono | Mapa do salão com o estado de cada mesa e as reservas das próximas 3 horas |

As páginas `/entregador` e `/admin/...` não têm link no menu de propósito.

## O que tem no site

- **Cardápio com fotos e filtros:** vegetariano, sem glúten e porção infantil. Sem foto, o prato mostra um desenho padrão.
- **Programa Fiel:** níveis Broto, Raiz e Árvore, cadastro com e-mail, login e barra de progresso até o próximo nível.
- **Acúmulo de pontos:** o dono informa o e-mail e o valor da compra, e cada R$ 1 vale 1 ponto. O nível sobe sozinho, e o cliente recebe um aviso quando isso acontece (na caixa de avisos de `/reservas`).
- **Histórico de compras:** a área Fiel lista as 50 compras mais recentes, com data, valor e pontos.
- **Estorno:** em `/admin/pontos`, o dono desfaz um lançamento errado. Os pontos saem, o registro fica (marcado como estornado) e o cliente recebe um aviso.
- **Reservas de mesa:** o cliente reserva data, horário e número de pessoas, cancela, confirma presença e entra na lista de espera. A mesa é escolhida sozinha, e os clientes Árvore têm mesas separadas e garantidas.
- **Mapa do salão:** o dono vê as 28 mesas (10 de 2 lugares, 12 de 4, 5 de 6 e 1 de 10) e troca o estado de cada uma: livre, reservada, ocupada ou conta pedida.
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

## Regras das reservas

| Regra | Valor |
|---|---|
| Funcionamento | Terça a domingo. Horários de 11h00 a 21h00, de 30 em 30 minutos |
| Duração da mesa | 2 horas |
| Tamanho do grupo | De 1 a 10 pessoas |
| Antecedência mínima | 3 horas |
| Antecedência máxima | 30 dias (Broto) ou 60 dias (Raiz e Árvore) |
| Reservas ativas por cliente | Até 3 |
| Tolerância de atraso | 15 minutos |
| Confirmação de presença | Até 2 horas antes. Sem confirmar, a mesa é liberada (clientes Árvore não precisam confirmar) |
| Sinal | R$ 30 por pessoa em grupos acima de 8, pago em até 30 minutos |
| Devolução do sinal ao cancelar | 100% com 24 horas ou mais de antecedência, 50% com 2 horas ou mais, e nada depois disso |
| Lista de espera | Até 3 por cliente. Quando abre uma mesa, o aviso vai primeiro para o nível mais alto, e o cliente tem 30 minutos para reservar |

O pagamento do sinal é só simulado: o botão "Pagar sinal (modo de teste)" aparece apenas fora de produção. As devoluções ficam registradas em `/admin/reservas`, e o dono marca como feitas depois de devolver o dinheiro por fora.

As regras ficam no topo do `reservas.py`.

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

4. Ligue o servidor de novo e entre com essa conta. Agora `/admin/pontos`, `/admin/entregas`, `/admin/reservas` e `/admin/salao` funcionam. Para quem não é o dono, essas páginas aparecem como "não encontrada".

## Testando a página dos motoboys

1. Como dono, abra `/admin/entregas`, cadastre um entregador (nome, celular com DDD e senha de 10 caracteres ou mais) e lance um pedido pronto.
2. Em uma janela anônima, abra `/entregador` e entre com o celular e a senha do entregador.
3. Aceite o pedido e aperte os botões até a entrega. O ganho do dia e da semana sobe no final.

## Testando as reservas

1. Crie um cadastro de cliente em `/fiel` (pode ser uma janela anônima) e abra `/reservas`.
2. Reserve uma mesa para uma data futura. Para grupo acima de 8 pessoas, o sinal aparece, e em modo de teste dá para pagar pelo botão.
3. Como dono, abra `/admin/reservas` para marcar a chegada, o sinal ou liberar a mesa, e `/admin/salao` para ver o mapa.
4. Lance compras do cliente em `/admin/pontos` até ele chegar ao nível Raiz (500 pontos). Ele recebe o aviso de nível novo em `/reservas`.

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
├── app.py                  servidor Flask: clientes, Fiel, pontos, estorno, segurança e rotas principais
├── cardapio.py             pratos, etiquetas dos filtros e escolha das fotos
├── entregas.py             pedidos, entregadores, status, ganhos, bônus e contatos
├── reservas.py             reservas, sinal, devoluções, lista de espera e avisos
├── salao.py                mapa do salão e estado das mesas
├── tornar_admin.py         transforma um cadastro em conta de dono
├── requirements.txt        dependências do projeto
├── .gitignore              arquivos que não vão para o GitHub (como o raiz.db)
├── templates/
│   ├── base.html           topo, menu e rodapé de todas as páginas
│   ├── index.html          página inicial e cardápio
│   ├── fiel.html           programa Fiel e área do cliente
│   ├── _historico.html     histórico de compras do cliente (incluído em fiel.html)
│   ├── reservas.html       reservas, lista de espera e avisos do cliente
│   ├── ajuda.html          central de ajuda
│   ├── admin_pontos.html   tela do dono para lançar pontos
│   ├── _admin_recentes.html últimos lançamentos com botão de estorno (incluído em admin_pontos.html)
│   ├── admin_reservas.html tela do dono para reservas e devoluções
│   ├── admin_salao.html    mapa do salão
│   ├── admin_entregas.html tela do dono para entregadores e pedidos
│   └── entregador.html     página dos motoboys
├── static/
│   ├── style.css           cores, tema escuro e layout para celular
│   ├── app.js              tema claro e escuro e filtros do cardápio
│   ├── logo.svg            logotipo
│   └── img/                fotos dos pratos e desenho padrão
├── docs/img/               capturas de tela usadas neste README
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
- Reservas protegidas no servidor: a escolha da mesa e o limite de reservas rodam dentro de uma transação, então dois clientes não pegam a mesma mesa ao mesmo tempo, e cada cliente só mexe nas próprias reservas.
- Estorno protegido contra clique duplo: um lançamento só pode ser estornado uma vez.
- Áreas do dono protegidas: só quem recebeu o papel de administrador pelo `tornar_admin.py` entra.
- Pedidos dos motoboys protegidos no servidor: dois entregadores não pegam o mesmo pedido, ninguém pula etapa, mexe no pedido de outro nem avança duas vezes com um clique duplo.

## Publicando de verdade

O modo de desenvolvimento é só para testes. Em um servidor real:

1. Defina a variável de ambiente `SECRET_KEY` com um valor longo e aleatório.
2. Defina `RAIZ_ENV=production`, que ativa o cookie seguro e o cabeçalho HSTS.
3. Use HTTPS e um servidor de produção, como Gunicorn (Linux) ou Waitress (Windows), no lugar de `python app.py`.
4. Confira o fuso horário do servidor: o bônus de pico dos motoboys e os horários das reservas usam a hora dele.
5. Não envie o `raiz.db` ao GitHub: ele guarda dados dos clientes e já está no `.gitignore`.

## O que ainda não tem

- Pedido online: hoje os pedidos prontos são lançados pelo dono.
- Pagamento real do sinal das reservas (hoje é simulado) e devolução automática.
- Aviso por e-mail ou mensagem: os avisos só aparecem dentro do site, em `/reservas`.
- Data de aniversário no cadastro, para entregar a sobremesa do nível Broto.
- Resgate dos pontos, do cashback e dos descontos (hoje os pontos só acumulam).
- Testes automáticos.
- Confirmação de e-mail e recuperação de senha dos clientes (o entregador já troca a própria senha).
- Painel completo do dono, com estoque e relatórios.
- Limite de tentativas compartilhado entre vários servidores (hoje fica na memória de um só).
