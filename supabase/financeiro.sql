-- =====================================================================
-- Financeiro do Mercado Glória — banco de dados
-- Rode este arquivo inteiro UMA vez no Supabase: menu "SQL Editor" →
-- "New query" → cole tudo → "Run".
--
-- Segurança: cada linha guarda o "dono" (o usuário logado). As regras
-- (RLS) abaixo só deixam cada usuário ver e mexer nas PRÓPRIAS linhas.
-- Quem não está logado não vê nada. Desligue o cadastro de novos
-- usuários no painel (veja FINANCEIRO.md) para que só você exista.
-- =====================================================================

create table if not exists public.lancamentos (
  id          bigint generated always as identity primary key,
  dono        uuid not null default auth.uid() references auth.users (id) on delete cascade,
  data        date not null default ((now() at time zone 'America/Sao_Paulo')::date),
  tipo        text not null check (tipo in ('entrada', 'saida')),
  descricao   text not null check (length(trim(descricao)) > 0),
  categoria   text not null,
  forma       text not null,
  valor       numeric(12, 2) not null check (valor > 0),
  criado_em   timestamptz not null default now()
);

create table if not exists public.contas (
  id             bigint generated always as identity primary key,
  dono           uuid not null default auth.uid() references auth.users (id) on delete cascade,
  tipo           text not null check (tipo in ('pagar', 'receber')),
  descricao      text not null check (length(trim(descricao)) > 0),
  categoria      text not null,
  vencimento     date not null,
  valor          numeric(12, 2) not null check (valor > 0),
  pago_em        date,
  forma          text,
  lancamento_id  bigint references public.lancamentos (id) on delete set null,
  criado_em      timestamptz not null default now()
);

create index if not exists lancamentos_dono_data on public.lancamentos (dono, data);
create index if not exists contas_dono_venc      on public.contas (dono, vencimento);

-- Liga as regras de acesso por linha
alter table public.lancamentos enable row level security;
alter table public.contas      enable row level security;

-- Visitante sem login: nenhum acesso
revoke all on public.lancamentos from anon;
revoke all on public.contas      from anon;
grant select, insert, update, delete on public.lancamentos to authenticated;
grant select, insert, update, delete on public.contas      to authenticated;

-- Usuário logado: só as próprias linhas
drop policy if exists "so_a_dona" on public.lancamentos;
create policy "so_a_dona" on public.lancamentos
  for all to authenticated
  using (dono = auth.uid())
  with check (dono = auth.uid());

drop policy if exists "so_a_dona" on public.contas;
create policy "so_a_dona" on public.contas
  for all to authenticated
  using (dono = auth.uid())
  with check (dono = auth.uid());

-- =====================================================================
-- OFERTA DO DIA
-- Você cadastra no financeiro (aba "Oferta do dia"). O site público lê
-- SOMENTE as ofertas de HOJE, pela visão oferta_hoje — nunca as futuras,
-- nem o resto do financeiro.
-- =====================================================================

create table if not exists public.ofertas (
  id          bigint generated always as identity primary key,
  dono        uuid not null default auth.uid() references auth.users (id) on delete cascade,
  dia         date not null,
  produto     text not null check (length(trim(produto)) > 0),
  detalhe     text,
  preco       numeric(10, 2) not null check (preco > 0),
  unidade     text not null,
  arte        text not null,              -- caminho da imagem no armazenamento "ofertas"
  criado_em   timestamptz not null default now()
);
create index if not exists ofertas_dia on public.ofertas (dia);

alter table public.ofertas enable row level security;

-- Você (logada): tudo nas suas ofertas
grant select, insert, update, delete on public.ofertas to authenticated;
drop policy if exists "so_a_dona" on public.ofertas;
create policy "so_a_dona" on public.ofertas
  for all to authenticated
  using (dono = auth.uid())
  with check (dono = auth.uid());

-- Visitante do site: só lê as colunas públicas, e só as ofertas de hoje
revoke all on public.ofertas from anon;
grant select (id, dia, produto, detalhe, preco, unidade, arte, criado_em) on public.ofertas to anon;
drop policy if exists "site_le_oferta_de_hoje" on public.ofertas;
create policy "site_le_oferta_de_hoje" on public.ofertas
  for select to anon
  using (dia = (now() at time zone 'America/Sao_Paulo')::date);

create or replace view public.oferta_hoje
  with (security_invoker = true) as
  select dia, arte, produto, detalhe, preco, unidade
  from public.ofertas
  where dia = (now() at time zone 'America/Sao_Paulo')::date
  order by criado_em;
grant select on public.oferta_hoje to anon, authenticated;

-- Armazenamento das artes (imagens): leitura pública, envio só por você
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('ofertas', 'ofertas', true, 5242880, array['image/jpeg', 'image/png', 'image/webp'])
on conflict (id) do update
  set public = true, file_size_limit = excluded.file_size_limit, allowed_mime_types = excluded.allowed_mime_types;

drop policy if exists "ofertas_dona_gerencia" on storage.objects;
create policy "ofertas_dona_gerencia" on storage.objects
  for all to authenticated
  using (bucket_id = 'ofertas' and (storage.foldername(name))[1] = auth.uid()::text)
  with check (bucket_id = 'ofertas' and (storage.foldername(name))[1] = auth.uid()::text);
