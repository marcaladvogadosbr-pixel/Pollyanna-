# Financeiro do Mercado Glória — passo a passo

Sistema financeiro **só seu**: entradas e saídas do caixa, contas a pagar e a
receber, resumo do mês, planilha para o contador e a **oferta do dia** do site. Fica no endereço
**mercadogloria.com.br/financeiro**, com login, e todas as contas são criadas
no **seu** nome.

## O que tem neste repositório

| Pasta / arquivo | O que é |
|---|---|
| `site/` | Cópia do site atual do Glória (página + imagens) |
| `site/financeiro/` | O sistema financeiro |
| `site/financeiro/config.js` | Onde entram os dados do seu banco de dados |
| `supabase/financeiro.sql` | Cria as tabelas, o armazenamento das artes e as regras de acesso |

## Como funciona a proteção

1. Só entra quem tem **e-mail e senha** cadastrados — e só você estará cadastrada.
2. O banco de dados tem regras (RLS) que só mostram os dados **para o dono**.
   Sem login, ninguém vê nada, nem com o endereço do banco.
3. A sessão fecha sozinha **ao fechar o navegador** ou após **30 minutos parada**.
4. A página não aparece no Google (`noindex`).
5. O site público só consegue ler **a oferta de hoje** (produto, preço e arte) —
   nada do financeiro e nem as ofertas agendadas para outros dias.

---

## 1. Criar o banco de dados (Supabase) — uns 10 minutos

1. Entre em **supabase.com** → *Start your project* → crie a conta com o **seu e-mail**.
2. *New project* → nome `financeiro-gloria`, região **South America (São Paulo)**,
   crie uma senha forte para o banco e **guarde-a**.
3. No menu da esquerda: **SQL Editor** → *New query* → cole todo o conteúdo de
   `supabase/financeiro.sql` → **Run**. Deve aparecer "Success".
4. **Authentication → Users → Add user → Create new user**: seu e-mail e uma senha
   forte. Marque *Auto Confirm User*.
5. **Authentication → Sign In / Providers**: **desligue** *Allow new users to sign up*.
   Assim ninguém mais consegue criar conta.
6. **Project Settings → API**: copie a **Project URL** e a **anon public key**.

> Plano gratuito: o projeto é pausado após 1 semana sem uso (é só reativar no painel).
> Para dados do caixa, o plano **Pro (US$ 25/mês)** é o mais seguro: não pausa e
> faz backup diário.

## 2. Colocar os dados no sistema

Abra `site/financeiro/config.js` (no GitHub: clique no arquivo → lápis ✏️) e troque:

```js
supabaseUrl: "https://SEU-PROJETO.supabase.co",
supabaseChave: "a anon public key que você copiou"
```

Clique em **Commit changes**.

Faça o mesmo no site, para a oferta do dia: em `site/index.html`, procure
`OFERTA_API` e troque `COLE_AQUI_A_PROJECT_URL` e `COLE_AQUI_A_ANON_PUBLIC_KEY`
pelos **mesmos dois valores**.

(Ou me mande os dois valores e eu coloco nos dois lugares.)

## 3. Publicar

Use uma conta de hospedagem **sua** (Vercel ou Cloudflare Pages), ligada a este
repositório do GitHub, com a pasta raiz **`site`**. Toda mudança salva no GitHub
vai ao ar sozinha.

- **Vercel:** *Add New → Project* → escolha o repositório → *Root Directory*: `site`
  → *Deploy*. Para uso comercial, a Vercel exige o plano **Pro**.
- **Cloudflare Pages:** *Workers & Pages → Create → Pages → Connect to Git* →
  escolha o repositório → *Build output directory*: `site` → *Save and Deploy*.

Depois, em *Domains*, ligue `mercadogloria.com.br` ao novo projeto e ajuste o DNS
no **Registro.br** conforme a hospedagem indicar. Só faça isso **depois** que o
domínio estiver no seu nome.

## 4. Usar no dia a dia

- **Lançamentos:** escolha *Entrada* ou *Saída*, valor (ex.: `1.234,56`), descrição,
  categoria e forma de pagamento → *Salvar*. O lápis ✎ edita, a lixeira apaga.
- **Contas:** cadastre boletos, aluguel, fornecedores. Use *Repetir todo mês* para
  contas fixas. Ao clicar **Paguei/Recebi**, a conta vira lançamento no caixa
  automaticamente. O botão ↺ desfaz.
- **Resumo:** entradas, saídas e saldo do mês; contas vencidas ou vencendo em 7 dias;
  gastos por categoria; entradas por forma de pagamento.
- **Oferta do dia:** escolha o dia, preço, unidade, produto e a arte (imagem em pé,
  1080 × 1920, como story do Instagram) → *Publicar oferta*. Se for para hoje, aparece
  no site na hora; se for outro dia, fica agendada e entra sozinha no dia certo.
  Dá para ter mais de uma oferta no mesmo dia. A lixeira tira a oferta do site.
- **Baixar planilha (CSV):** abre no Excel/Google Planilhas — bom para o contador.
- **Trocar categorias ou formas de pagamento:** no início do `<script>` de
  `site/financeiro/index.html` estão as listas `CATEGORIAS` e `FORMAS`.

## 5. Segurança — checklist

- [ ] Repositório do GitHub como **privado** (Settings → General → Danger Zone →
      Change visibility)
- [ ] Verificação em duas etapas no GitHub, Supabase, hospedagem e Registro.br
- [ ] Cadastro de novos usuários **desligado** no Supabase
- [ ] Sua prima **sem acesso** a nenhuma dessas contas
