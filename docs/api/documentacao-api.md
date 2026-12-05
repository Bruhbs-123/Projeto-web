# Documentação da API REST — adote.anim

**Versão:** 1.0.0 · **Formato:** JSON · **Implementação:** Django REST Framework + Simple JWT

| | Local | Publicada |
|---|---|---|
| URL-base | `http://127.0.0.1:8000/api/` | `https://[URL-DA-APLICACAO]/api/` |
| Swagger (interativo) | `http://127.0.0.1:8000/api/docs/` | `https://[URL-DA-APLICACAO]/api/docs/` |
| Redoc | `http://127.0.0.1:8000/api/redoc/` | `https://[URL-DA-APLICACAO]/api/redoc/` |
| Esquema OpenAPI | `/api/schema/` · arquivo [`openapi.yaml`](openapi.yaml) | |

## 1. Autenticação (token JWT)

A consulta de animais disponíveis é **pública**. Todo o resto exige um **token JWT** de um usuário cadastrado no sistema (contas criadas pela administração em `/admin/`).

**1) Obter o token**

```http
POST /api/token/
Content-Type: application/json

{"username": "seu_usuario", "password": "sua_senha"}
```

Resposta `200`:

```json
{"refresh": "eyJhbGciOi...", "access": "eyJhbGciOi..."}
```

**2) Usar o token** em cada requisição protegida:

```http
Authorization: Bearer eyJhbGciOi...
```

**3) Renovar** (o `access` vale 15 minutos; o `refresh`, 1 dia):

```http
POST /api/token/refresh/
Content-Type: application/json

{"refresh": "eyJhbGciOi..."}
```

No Swagger, clique em **Authorize** e cole só o token `access`.

## 2. Endpoints

| Método | Rota | Acesso | Descrição |
|---|---|---|---|
| POST | `/api/token/` | Público | Gera os tokens `access` e `refresh` |
| POST | `/api/token/refresh/` | Público | Gera um novo `access` |
| GET | `/api/animais/` | Público | Lista os animais disponíveis (com token: todos) |
| GET | `/api/animais/{id}/` | Público | Detalhes de um animal disponível (com token: qualquer um) |
| POST | `/api/animais/` | Token | Cadastra um animal |
| PUT / PATCH | `/api/animais/{id}/` | Token | Altera um animal |
| DELETE | `/api/animais/{id}/` | Token | Exclui um animal |
| GET | `/api/animais/{id}/vacinas/` | Token | Histórico de vacinas do animal |
| GET / POST | `/api/tutores/` | Token | Lista (filtro `nome`) / cadastra tutores |
| GET / PUT / PATCH / DELETE | `/api/tutores/{id}/` | Token | Detalha, altera, exclui um tutor |
| GET / POST | `/api/vacinas/` | Token | Lista (filtro `animal`) / registra vacinas |
| GET / PUT / PATCH / DELETE | `/api/vacinas/{id}/` | Token | Detalha, altera, exclui uma vacina |

### Filtros de `GET /api/animais/` (combináveis)

| Parâmetro | Valores | Exemplo |
|---|---|---|
| `especie` | `cachorro`, `gato`, `outro` | `?especie=gato` |
| `porte` | `P`, `M`, `G` | `?porte=P` |
| `idade` | inteiro (anos) | `?idade=2` |
| `cep` | 8 dígitos, com ou sem traço | `?cep=70040-010` |
| `page` | número da página | `?page=2` |

Filtro inválido retorna `400` com a explicação de cada campo.

### Paginação

20 itens por página:

```json
{
  "count": 42,
  "next": "http://127.0.0.1:8000/api/animais/?page=2",
  "previous": null,
  "results": [ ... ]
}
```

## 3. Exemplos

**Listar gatos de porte pequeno (público)**

```http
GET /api/animais/?especie=gato&porte=P
```

```json
{
  "count": 1,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": 2,
      "nome": "Mimi",
      "especie": "gato",
      "especie_nome": "Gato",
      "raca": "Abyssinian",
      "idade": 2,
      "porte": "P",
      "porte_nome": "Pequeno",
      "descricao": "Brincalhona",
      "cep": "70040010",
      "foto_url": "https://cdn2.thecatapi.com/images/xyz.jpg",
      "disponivel_adocao": true,
      "tutor": null,
      "data_adocao": null
    }
  ]
}
```

O campo `tutor` traz só o id: e-mail, telefone e endereço do tutor nunca aparecem na consulta pública.

**Cadastrar um animal (token)**

```http
POST /api/animais/
Authorization: Bearer eyJhbGciOi...
Content-Type: application/json

{"nome": "Luna", "especie": "gato", "idade": 1, "porte": "P", "cep": "70040-010"}
```

Resposta `201` com o animal criado (o CEP é salvo só com os dígitos).

**Erro de validação**

```http
POST /api/animais/
Authorization: Bearer eyJhbGciOi...

{"nome": "", "especie": "dragao", "idade": -1, "porte": "X", "cep": "123"}
```

Resposta `400`:

```json
{
  "nome": ["Este campo pode não estar em branco."],
  "especie": ["\"dragao\" não é uma escolha válida."],
  "idade": ["A idade deve estar entre 0 e 40 anos."],
  "porte": ["\"X\" não é uma escolha válida."],
  "cep": ["O CEP deve ter 8 dígitos."]
}
```

**Registrar uma vacina (token)**

```http
POST /api/vacinas/
Authorization: Bearer eyJhbGciOi...

{"animal": 2, "nome_vacina": "Antirrábica", "data_aplicacao": "2026-12-01", "proxima_dose": "2027-12-01"}
```

Regras: a aplicação não pode ser futura e a próxima dose deve ser depois da aplicação (`400` caso contrário).

## 4. Códigos de status

| Código | Quando |
|---|---|
| 200 | Consulta ou alteração feita |
| 201 | Registro criado |
| 204 | Registro excluído |
| 400 | Dados ou filtros inválidos (o corpo diz qual campo e por quê) |
| 401 | Sem token, token inválido/expirado, ou usuário e senha errados em `/api/token/` |
| 404 | Registro não existe (ou animal já adotado, na consulta pública) |
| 405 | Método não permitido na rota |
| 429 | Limite de requisições atingido |

Formato do erro `401`:

```json
{"detail": "As credenciais de autenticação não foram fornecidas."}
```

## 5. Limites de uso

- Sem token: **100 requisições por hora** por IP.
- Com token: **1000 requisições por hora** por usuário.
- Passou do limite: `429`, com o cabeçalho `Retry-After` dizendo quantos segundos esperar.

## 6. Teste rápido com curl

```bash
# público
curl http://127.0.0.1:8000/api/animais/?especie=gato

# sem token -> 401
curl -X POST http://127.0.0.1:8000/api/animais/ -H "Content-Type: application/json" -d '{"nome":"Luna"}'

# token
curl -X POST http://127.0.0.1:8000/api/token/ -H "Content-Type: application/json" \
     -d '{"username":"seu_usuario","password":"sua_senha"}'

# com token -> 201
curl -X POST http://127.0.0.1:8000/api/animais/ \
     -H "Authorization: Bearer COLE_O_ACCESS_AQUI" -H "Content-Type: application/json" \
     -d '{"nome":"Luna","especie":"gato","idade":1,"porte":"P","cep":"70040-010"}'
```

Os testes automatizados da API ficam em [`api/tests.py`](../../api/tests.py) (`python manage.py test api`).
