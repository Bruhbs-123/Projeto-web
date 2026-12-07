Readme · MD
<div align="center">

# **Adote.anim**

**Plataforma web para adoção e acompanhamento de animais**

[![Status](https://img.shields.io/badge/status-em_desenvolvimento-yellow)]()
[![Versão](https://img.shields.io/badge/versão-0.1.0-blue)]()
[![Licença](https://img.shields.io/badge/licença-acadêmica-lightgrey)]()

</div>

---

**Instituição:** [CEUB]
**Curso:** [ADS]
**Disciplina:** Desenvolvimento Web
**Turma / Semestre:** [2026.02]
**Professor(a):** Felippe Pires Ferreira
**Status do projeto:** Em desenvolvimento
 
---
 
## Sumário
 
- [1. Descrição do projeto](#1-descrição-do-projeto)
- [2. Funcionalidades](#2-funcionalidades)
- [3. Demonstração](#3-demonstração)
- [4. Tecnologias utilizadas](#4-tecnologias-utilizadas)
- [5. Arquitetura](#5-arquitetura)
- [6. Organização dos diretórios](#6-organização-dos-diretórios)
- [7. Participantes](#7-participantes)
- [8. Como executar](#8-como-executar)
- [9. Configuração](#9-configuração)
- [10. Testes](#10-testes)
- [11. Uso de inteligência artificial](#11-uso-de-inteligência-artificial)
- [12. Contribuição e fluxo de trabalho](#12-contribuição-e-fluxo-de-trabalho)
- [13. Histórico de versões](#13-histórico-de-versões)
- [14. Limitações e próximos passos](#14-limitações-e-próximos-passos)
- [15. Licença, referências e contato](#15-licença-referências-e-contato)
---
 
## 1. Descrição do projeto
 
A AdoteApp é uma plataforma web que conecta ONGs e protetores de animais a possíveis adotantes, ao mesmo tempo em que ajuda tutores a organizar a rotina de cuidados dos seus pets. De um lado, abrigos e protetores cadastram animais disponíveis para adoção, com informações como espécie, porte, idade e localização. Do outro, tutores acompanham o histórico de vacinas e consultas de seus animais, com apoio de preenchimento automático de endereço e importação de dados de raça.
 
O problema que o projeto ataca é a dispersão de informações sobre animais para adoção e a dificuldade de acompanhar a saúde do pet após a adoção — informações que hoje costumam ficar espalhadas em redes sociais, planilhas ou na memória do tutor.
 
### Objetivos
 
- **Objetivo geral:** desenvolver uma aplicação web que centralize o cadastro de animais para adoção e o acompanhamento da rotina de cuidados (vacinas e consultas) dos pets já adotados.
- **Objetivos específicos:**
  - Permitir que ONGs/protetores cadastrem, editem e removam animais disponíveis para adoção.
  - Permitir que tutores registrem e consultem o histórico de vacinas e consultas de seus pets.
  - Buscar animais disponíveis por porte, idade, espécie ou localização (CEP).
  - Gerar relatórios de adoções realizadas no mês e de vacinas pendentes.
  - Expor uma API REST pública com a lista de animais disponíveis, consumível por sites parceiros.
  - Integrar a ViaCEP (preenchimento automático de endereço) e a Dog API / Cat API (dados e fotos de raças).
### Público-alvo
 
- ONGs e protetores independentes de animais
- Tutores de pets adotados, que precisam gerenciar vacinas e consultas
- Sites parceiros interessados em exibir animais disponíveis para adoção via API
---
 
## 2. Funcionalidades
 
| Funcionalidade | Descrição | Status |
| --- | --- | --- |
| Cadastro de animais | Criação, edição, exclusão e ficha do animal, com status (Disponível, Em processo, Adotado, Inativo). O abrigo envia a foto real do animal (JPG, PNG ou WEBP, até 5 MB) | Implementada |
| Cadastro de tutores e abrigos | Registro de tutores e abrigos/protetores, com endereço preenchido via ViaCEP. O abrigo cadastra o adotante na hora da adoção (link "Cadastrar adotante" na tela de adoção) | Implementada |
| Histórico de vacinas e consultas | Registro e consulta do histórico de saúde de cada animal, com validação de datas | Implementada |
| Pedido de adoção (UC06) | Na ficha de um animal disponível, o tutor clica em "Quero adotar" e envia uma mensagem; o animal fica "Em processo" (um pedido por vez, garantido no banco) e o abrigo é avisado por e-mail e por um contador no menu. O abrigo aprova (e registra a adoção) ou recusa; o tutor acompanha e pode cancelar em "Meus pedidos" | Implementada |
| Registro de adoções | Vincula animal e tutor; o animal passa automaticamente para "Adotado". A lista é pública, mas tutor e observações só aparecem para abrigo e administrador | Implementada |
| Busca de animais | Filtro por espécie, porte, idade, situação e região (CEP), na tela e na API | Implementada |
| Relatório de adoções | Animais adotados no mês, com filtro de mês; imprimível (ou salvo em PDF) e exportável em CSV. Só abrigo e administrador (mostra nomes de tutores) | Implementada |
| Relatório de vacinas pendentes | Calendário de vacinas a vencer e atrasadas | Implementada |
| API REST própria | Endpoint público somente leitura (`GET /api/v1/animais/`), com filtros, paginação e documentação Swagger | Implementada |
| Importação de dados de raça | Consumo da Dog API / Cat API ao cadastrar um animal: lista de raças e uma foto da raça, usada só se o abrigo não enviar a foto real (aparece com o aviso "Foto ilustrativa da raça") | Implementada (exige chave gratuita) |
| Login e perfis de acesso | Cadastro de conta com perfil Abrigo ou Tutor; cada perfil só altera o que lhe cabe | Implementada |
| Privacidade por posse do animal | O abrigo só edita os próprios animais; vacinas e consultas só aparecem para quem cuida do animal (o abrigo antes da adoção, o tutor depois); a lista de tutores (dados pessoais) só aparece para abrigos, e cada tutor vê só o próprio cadastro; o abrigo só altera adotantes que ainda não têm conta (depois que a pessoa cria a conta, os dados são dela) | Implementada |
| Mensagens de retorno | Aviso de sucesso depois de cadastrar, editar ou excluir, e de erro quando o formulário tem problema (framework de mensagens do Django) | Implementada |
| Página de abrigos | Cards com foto, descrição, contato, quantos animais estão para adoção e já foram adotados, e botão "Ver animais" | Implementada |
| Identidade visual | Paleta, tipografia Inter e logotipo aplicados em todas as telas, layout responsivo | Implementada |
| Navegação | Menu curto por perfil, com o item da página atual destacado: visitante (Início, Abrigos), tutor (+ Meus pedidos, Saúde) e abrigo (+ Adoções, Saúde). "Início" é a página inicial com a busca de pets; Saúde e Adoções têm abas internas; a conta fica num menu com o nome da pessoa; no celular, o menu abre pelo botão ☰ | Implementada |

*Atualize a coluna “Status” (Implementada / Em andamento / Planejada) conforme o desenvolvimento avança.*
 
### Requisitos não funcionais
 
- **Desempenho:** [PREENCHER — ex.: respostas da API em menos de 2 segundos]
- **Segurança:** senhas armazenadas com hash; HTTPS em produção; `DEBUG=False`; segredos fora do repositório
- **Usabilidade:** interface responsiva para desktop e dispositivos móveis
- **Disponibilidade:** aplicação publicada em domínio/subdomínio acessível durante o período de avaliação
---
 
## 3. Demonstração
 
*Inclua capturas de tela reais em `images/` assim que as telas estiverem prontas.*
 
| Tela | Descrição |
| --- | --- |
| Lista de animais | Catálogo de animais disponíveis, com filtros de busca |
| Ficha do animal | Detalhes do pet, incluindo dados importados da Dog/Cat API |
| Cadastro de tutor/abrigo | Formulário com endereço preenchido automaticamente via ViaCEP |
| Painel de vacinas | Histórico e calendário de vacinas por animal |
 
**Protótipo visual:** [Figma — Adote.anim](https://www.figma.com/design/AH6WseuknkiNPtpfBXwWO6)

**Documentação visual:** [identidade visual](docs/prototipos/identidade-visual/README.md) · [wireframes](docs/prototipos/wireframes/README.md) · [protótipos desktop](docs/prototipos/desktop/README.md) · [protótipos mobile](docs/prototipos/Mobile/README.md)
 
---
 
## 4. Tecnologias utilizadas
 
| Camada | Tecnologia | Versão |
| --- | --- | --- |
| Linguagem | Python | 3.12 ou superior |
| Backend | Django | 6.1.1 |
| API REST | Django REST Framework | 3.18.1 |
| Documentação da API | drf-spectacular (OpenAPI 3, Swagger e Redoc) | 0.30.0 |
| Imagens (fotos enviadas) | Pillow (exigido pelo `ImageField` do Django) | 13.0.0 |
| Banco de dados | SQLite (desenvolvimento) | embutido no Python |
| Frontend | Templates Django + HTML5, CSS3 e JavaScript (Fetch API) | — |
| Testes | Django Test Runner (`unittest`) e `unittest.mock` | embutidos no Django e no Python |
| Infraestrutura | [PREENCHER — ex.: Docker, GitHub Actions] | — |
| Outras ferramentas | Git, VS Code, Postman | — |
| APIs externas | ViaCEP, Dog API / Cat API | — |
 
---
 
## 5. Arquitetura
 
A solução segue uma arquitetura em camadas típica de aplicações Django: apresentação (templates), aplicação (views), domínio (models) e persistência (banco de dados relacional). O backend também expõe uma API REST própria, consumida por terceiros, e consome duas APIs externas (ViaCEP e Dog/Cat API) para enriquecer o cadastro de tutores/abrigos e de animais.
 
```text
[Usuário / Site parceiro] → [Templates / API REST] → [Views Django] → [Models] → [Banco de dados]
                                                              ↓
                                          [ViaCEP]  [Dog API / Cat API]
```
 
**Decisões relevantes:**
 
- Uso de API REST própria (DRF) para permitir que sites parceiros consumam a lista de animais disponíveis.
- Persistência relacional, pois as entidades (Animal, Tutor, Abrigo, Vacina, Consulta, Adoção) têm relacionamentos bem definidos entre si.
- Integração com a ViaCEP no cadastro de tutores/abrigos, com o endereço resultante sendo usado depois na busca por localização — não é uma chamada isolada.
- Integração com a Dog API / Cat API no cadastro de animais, para sugerir dados e fotos de raça.
### Endpoints principais
 
URL-base: `/api/v1/` (versão 1.0.0). Não exige autenticação.

| Método | Rota | Descrição | Respostas |
| --- | --- | --- | --- |
| `GET` | `/api/v1/animais/` | Lista os animais disponíveis para adoção (10 por página, `?page=2` para a próxima) | `200` |
| `GET` | `/api/v1/animais/{id}/` | Detalhes de um animal disponível | `200`; `404` se não existe ou não está disponível |
| `POST`, `PUT`, `PATCH`, `DELETE` | qualquer rota | Não permitidos (API somente leitura) | `405` |

A API é **somente leitura**: cadastro, edição e exclusão são feitos pelas telas do sistema, com login. Filtros opcionais: `?especie=gato`, `?porte=P`, `?idade_max=3`, `?cep=70000000` (mesma região pelos 5 primeiros dígitos), `?abrigo=1` (animais de um abrigo). Os filtros podem ser combinados. O tutor não é exposto na API, para proteger dados pessoais.

**Documentação da API (OpenAPI 3, gerada pelo drf-spectacular a partir do código):**

- Swagger (testar as rotas no navegador): `/api/v1/docs/` (o endereço `/api/` leva para ela)
- Redoc (leitura): `/api/v1/redoc/`
- Arquivo OpenAPI: `/api/v1/schema/` (YAML; `?format=json` para JSON)
 
---
 
## 6. Organização dos diretórios
 
```text
.
├── README.md              # Documentação principal do projeto
├── .env.example           # Modelo de variáveis de ambiente (sem segredos)
├── manage.py              # Comandos do Django (runserver, test, migrate)
├── requirements.txt       # Bibliotecas do projeto
├── adote_app/             # Configuração do projeto (settings.py, urls.py)
├── contas/                # App: login, cadastro de conta, perfis Abrigo/Tutor e página inicial
├── animais/               # App: animais, adoções, busca, Dog/Cat API e API REST
├── tutores/               # App: tutores, abrigos e ViaCEP
├── saude/                 # App: vacinas, consultas e vacinas pendentes
├── templates/             # Templates comuns (base, página inicial, login, cadastro)
├── static/                # CSS, JavaScript e imagens
├── docs/                  # Modelagem, arquitetura, protótipos e plano de integração
├── fotos_testes/          # Evidências dos testes manuais
└── images/                # Figuras da documentação
```
 
| Diretório / arquivo | Função |
| --- | --- |
| `adote_app/` | Configurações gerais e rotas principais |
| `contas/`, `animais/`, `tutores/`, `saude/` | Apps Django: cada um com `models.py`, `views.py`, `urls.py`, `templates/` e `tests.py` |
| `*/services.py` | Comunicação com as APIs externas (ViaCEP, Dog API, Cat API), com timeout e tratamento de erro |
| `animais/serializers.py`, `animais/api.py` | API REST pública |
| `templates/`, `static/` | Layout comum e identidade visual |
| `docs/` | Artefatos de análise e modelagem |
| `fotos_testes/` | Prints dos testes manuais |

---

## 7. Participantes
 
| Nome | Matrícula | Função no projeto |
| --- | --- | --- |
| Bruna | [PREENCHER] | Documentação / Visão |
| Rafael | [PREENCHER] | Arquitetura / Dados |
| Isadora | [PREENCHER] | Design / Identidade Visual |
| Ana Clara | [PREENCHER] | Dev Backend |
| Renata | [PREENCHER] | Dev Integração (busca, relatórios, APIs externas) |
 
**Professor(a) responsável:** Felippe Pires Ferreira
 
---
 
## 8. Como executar
 
### Pré-requisitos
 
- Git
- Python 3.13
- [PREENCHER — outros pré-requisitos, ex.: Docker]
### Instalação e execução
 
```bash
# 1. Clonar o repositório
git clone [URL_DO_REPOSITORIO]
cd [NOME_DA_PASTA]
 
# 2. Criar e ativar ambiente virtual
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
 
# 3. Instalar dependências
pip install -r requirements.txt
 
# 4. Configurar variáveis de ambiente (opcional em desenvolvimento)
# veja .env.example; no Windows: setx DOG_API_KEY "sua_chave"
 
# 5. Criar as tabelas e os perfis Abrigo e Tutor
python manage.py migrate
 
# 6. (Opcional) Criar um administrador para o /admin
python manage.py createsuperuser
 
# 7. Executar a aplicação
python manage.py runserver
```
 
**Acesso local:** http://localhost:8000 · Para cadastrar animais ou vacinas, crie uma conta em "Criar conta" escolhendo o perfil Abrigo ou Tutor.
 
### Modo demonstração (apresentação)

```bash
python manage.py criar_demo   # abrigos, tutores, animais com foto, adoção, vacinas e consulta de exemplo
python manage.py runserver
```

Com `DEBUG` ligado, aparece no topo de todas as páginas uma barra **"Modo demonstração"** com os botões **Visitante**, **Abrigo** e **Tutor**: um clique troca de perfil, sem senha. Ao virar **Visitante** numa página que pede login (ex.: Adotantes), a pessoa vai para a página inicial em vez de cair na tela de login. A tela de login também mostra os botões **Abrigo** e **Tutor**, que entram e já levam para a página que a pessoa tentou abrir. As contas `demo_abrigo` e `demo_tutor` não têm senha (não entram pelo usuário e senha) e a barra some em produção (`DJANGO_DEBUG=False`), a não ser que `DJANGO_DEMO=True`.

### Implantação

- **Ambiente:** PythonAnywhere (plano gratuito), com HTTPS
- **URL de produção:** [PREENCHER — https://USUARIO.pythonanywhere.com]
- **Observações:** as variáveis de ambiente ficam no arquivo WSGI do PythonAnywhere (nunca no Git)

**Passo a passo**

1. Criar a conta em pythonanywhere.com (plano *Beginner*). O nome de usuário vira o endereço do site.
2. Em *Consoles* → *Bash*:
   ```bash
   git clone https://github.com/Bruhbs-123/Projeto-web.git
   cd Projeto-web
   python3.12 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   python manage.py migrate
   python manage.py collectstatic
   python manage.py createsuperuser
   python manage.py criar_demo          # dados de exemplo (opcional)
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
   O último comando gera a `DJANGO_SECRET_KEY` usada no passo 4.
3. Em *Web* → *Add a new web app* → *Manual configuration* → *Python 3.12*. Preencher:
   - *Source code*: `/home/USUARIO/Projeto-web`
   - *Virtualenv*: `/home/USUARIO/Projeto-web/venv`
   - *Static files*: `/static/` → `/home/USUARIO/Projeto-web/staticfiles` e `/media/` → `/home/USUARIO/Projeto-web/media`
   - *Force HTTPS*: ligado
4. Abrir o *WSGI configuration file* e trocar o conteúdo por:
   ```python
   import os, sys
   caminho = '/home/USUARIO/Projeto-web'
   if caminho not in sys.path:
       sys.path.insert(0, caminho)

   os.environ['DJANGO_SETTINGS_MODULE'] = 'adote_app.settings'
   os.environ['DJANGO_DEBUG'] = 'False'
   os.environ['DJANGO_SECRET_KEY'] = 'CHAVE_GERADA_NO_PASSO_2'
   os.environ['DJANGO_ALLOWED_HOSTS'] = 'USUARIO.pythonanywhere.com'
   os.environ['DJANGO_CSRF_TRUSTED_ORIGINS'] = 'https://USUARIO.pythonanywhere.com'
   os.environ['DOG_API_KEY'] = 'CHAVE_DA_DOG_API'
   os.environ['CAT_API_KEY'] = 'CHAVE_DA_CAT_API'
   # os.environ['DJANGO_DEMO'] = 'True'   # só no dia da apresentação (entra sem senha!)

   from django.core.wsgi import get_wsgi_application
   application = get_wsgi_application()
   ```
5. Clicar em **Reload** e abrir o endereço.

**Para atualizar depois de novos commits:** no console Bash, `cd Projeto-web && git pull && source venv/bin/activate && pip install -r requirements.txt && python manage.py migrate && python manage.py collectstatic --noinput`, e depois **Reload** na aba *Web*.

**Cuidados**

- Com `DJANGO_DEBUG=False`, o Django força HTTPS (`SECURE_SSL_REDIRECT`), envia HSTS (1 hora, ajustável por `DJANGO_HSTS_SECONDS`) e só manda cookies por HTTPS. `python manage.py check --deploy` confere essas configurações.
- **Fotos enviadas:** ficam na pasta `media/` (fora do Git), entregue em `/media/` pelo mapeamento do passo 3. Em serviços com disco temporário, como o Render gratuito, as fotos se perdem a cada nova publicação.
- **APIs externas:** no plano gratuito, o servidor só acessa os sites de uma lista liberada pelo PythonAnywhere. Se a ViaCEP ou a Dog/Cat API não estiverem nela, os formulários mostram o aviso e deixam preencher à mão.
- **E-mail:** sem `DJANGO_EMAIL_HOST`, o aviso de pedido de adoção não é enviado (aparece só no log). Para enviar de verdade, configurar `DJANGO_EMAIL_HOST`, `DJANGO_EMAIL_PORT`, `DJANGO_EMAIL_USER` e `DJANGO_EMAIL_PASSWORD` no WSGI (veja `.env.example`).
- **Modo demonstração:** desligado em produção. Se ligado (`DJANGO_DEMO=True`), qualquer pessoa entra como o abrigo e o tutor de exemplo sem senha.
- O site gratuito precisa ser renovado periodicamente pelo botão da aba *Web*.

---
 
## 9. Configuração
 
| Variável | Obrigatória | Descrição | Exemplo |
| --- | --- | --- | --- |
| `DJANGO_SECRET_KEY` | Em produção | Chave de segurança do Django (há um valor só para desenvolvimento) | `[gerar localmente]` |
| `DJANGO_DEBUG` | Em produção | `True` em desenvolvimento, `False` em produção | `False` |
| `DJANGO_ALLOWED_HOSTS` | Em produção | Hosts autorizados, separados por vírgula | `adoteanim.exemplo.com` |
| `DJANGO_DEMO` | Não | Liga a barra do modo demonstração (padrão: igual ao `DJANGO_DEBUG`) | `False` |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | Em produção com HTTPS | Origens confiáveis para formulários | `https://adoteanim.exemplo.com` |
| `DOG_API_KEY` / `CAT_API_KEY` | Para listar raças | Chave gratuita da Dog API / Cat API | `[gerar na plataforma da API]` |

Credenciais reais devem ficar apenas no arquivo `.env` (não versionado).
 
---
 
## 10. Testes
 
```bash
python manage.py test
```
 
| Tipo | Ferramenta | O que verifica |
| --- | --- | --- |
| Unitários | Django Test Runner (`unittest`) e `unittest.mock` | Regras de negócio isoladas (ex.: cálculo de vacinas pendentes) |
| Integração | Django Test Client | API própria, telas, permissões por perfil, regra de posse do animal e integração com banco de dados |
| Manuais | Checklist em `docs/` | Fluxos principais: cadastro, busca, relatório, integração externa |
 
**Cobertura atual:** 133 testes automatizados, todos passando (porcentagem de cobertura não medida).
 
---
 
## 11. Uso de inteligência artificial
 
Este repositório segue a política de uso de IA da disciplina (semáforo pedagógico):
 
![Política de uso de IA — semáforo](images/semaforo.png)
 
| Situação | Significado |
| --- | --- |
| **Vermelho — uso proibido** | Atividades de autonomia intelectual (ex.: provas presenciais sem consulta). |
| **Amarelo — uso limitado** | IA pode ser ferramenta auxiliar, desde que haja declaração de uso. |
| **Verde — uso permitido** | Uso livre ao longo da atividade acadêmica. |
 
### Declaração de uso
 
> Este campo precisa ser preenchido honestamente pela equipe, refletindo o uso real feito durante o desenvolvimento. Não preenchi por vocês.
 
- **Houve uso de IA neste projeto?** [PREENCHER — Sim / Não]
- **Ferramentas utilizadas:** [PREENCHER — ex.: ChatGPT, GitHub Copilot, Claude — ou "nenhuma"]
- **Finalidade:** [PREENCHER — ex.: revisão de texto, geração de esboço de testes, dúvidas de sintaxe]
- **O que NÃO foi delegado à IA:** [PREENCHER — ex.: definição do problema, modelagem, implementação das regras de negócio, testes finais]
*Lembrete: a especificação do projeto (Documento de Visão, casos de uso, arquitetura etc.) precisa ser produzida individualmente por cada aluno, sem uso de IA generativa para gerar o conteúdo diretamente — conforme a orientação do próprio enunciado.*
 
---
 
## 12. Contribuição e fluxo de trabalho
 
### Branches
 
- `main` — versão estável para avaliação
- `develop` — integração do grupo *(opcional)*
- `feat/[nome]` — nova funcionalidade
- `fix/[nome]` — correção de defeito
- `docs/[nome]` — alterações só de documentação
### Commits
 
Use mensagens curtas e no imperativo, por exemplo:
 
- `feat: adiciona cadastro de animais`
- `fix: corrige filtro de busca por CEP`
- `docs: atualiza cronograma de planejamento`
### Passos sugeridos
 
1. Criar uma branch a partir de `main`.
2. Implementar e testar localmente.
3. Abrir um *pull request* para revisão do grupo.
4. Só então integrar à branch principal.
**Issues e quadro de tarefas:** [PREENCHER — link do GitHub Projects, Trello ou similar]
 
---
 
## 13. Histórico de versões
 
| Versão | Data | Descrição |
| --- | --- | --- |
| `0.2.0` | 06/12/2026 | API REST própria, login e perfis, abrigos, adoções, consultas, busca na tela e identidade visual |
| `0.1.0` | 04/10/2026 | Estrutura inicial do repositório e documentação da Fase 1 |
 
---
 
## 14. Limitações e próximos passos
 
### Problemas conhecidos
 
- A Dog API e a Cat API exigem chave gratuita para listar raças; sem ela, o sistema mostra a mensagem de erro e permite digitar a raça manualmente.
- Os perfis controlam *o que* cada usuário pode fazer, mas ainda não *de quem* são os dados (um abrigo pode editar animais de outro abrigo).
- O arquivo `db.sqlite3` ainda está versionado no repositório.

### Roadmap
 
- [x] Implementar autenticação de tutores e ONGs/abrigos
- [x] Implementar API REST própria (`GET /api/v1/animais/`) com documentação Swagger
- [x] Integrar ViaCEP no cadastro de tutores/abrigos
- [x] Integrar Dog API / Cat API no cadastro de animais
- [ ] Vincular cada conta ao seu abrigo/tutor (cada um edita só os próprios dados)
- [ ] Trocar SQLite por PostgreSQL em produção
- [ ] Executar e documentar análises SAST e DAST
- [ ] Publicar aplicação com HTTPS

---

## 15. Licença, referências e contato
 
**Licença:** Uso exclusivamente acadêmico
 
Este material destina-se a fins educacionais.
 
### Documentação complementar
 
- Documento de Visão: [`docs/Documento de visão-1.pdf`](docs/Documento%20de%20vis%C3%A3o-1.pdf)
- Arquitetura em camadas: [`docs/Arquitetura em Camadas.pdf`](docs/Arquitetura%20em%20Camadas.pdf)
- Modelagem (casos de uso, classes, banco de dados): [`docs/modelagem/`](docs/modelagem/)
- Plano de integração: [`docs/plano_integração.md`](docs/plano_integra%C3%A7%C3%A3o.md)
- Backlog: [`docs/Backlog`](docs/Backlog)
- Casos de teste e resultados: [`docs/Testes`](docs/Testes)
- Relatório de segurança: [`docs/Relatório de Segurança`](docs/Relat%C3%B3rio%20de%20Seguran%C3%A7a)
- Contrato da API: documentação interativa no próprio sistema, em `/api/v1/docs/` (Swagger) e `/api/v1/redoc/`
- Protótipos: [identidade visual](docs/prototipos/identidade-visual/README.md) · [wireframes](docs/prototipos/wireframes/README.md) · [desktop](docs/prototipos/desktop/README.md) · [mobile](docs/prototipos/Mobile/README.md)

### Referências
 
- [PREENCHER — bibliografia consultada, documentação oficial das tecnologias usadas]
### Contato
 
Dúvidas sobre o projeto: [PREENCHER — e-mail institucional do grupo ou issue no repositório]
 
**Agradecimentos:** Professor Felippe Pires Ferreira
