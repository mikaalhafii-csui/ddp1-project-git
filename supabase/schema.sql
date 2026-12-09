create table if not exists public.parking_state (
    id smallint primary key check (id = 1),
    version bigint not null default 0,
    state jsonb not null,
    updated_at timestamptz not null default now()
);

alter table public.parking_state enable row level security;
revoke all on public.parking_state from anon, authenticated;
grant all on public.parking_state to service_role;

create table if not exists public.parking_reports (
    id uuid primary key default gen_random_uuid(),
    category text not null,
    location text not null,
    description text not null,
    status text not null default 'new'
        check (status in ('new', 'reviewing', 'resolved')),
    admin_note text not null default '',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

alter table public.parking_reports enable row level security;
revoke all on public.parking_reports from anon, authenticated;
grant all on public.parking_reports to service_role;

create or replace function public.initialize_parking_state(p_state jsonb)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
    result jsonb;
begin
    insert into public.parking_state (id, version, state)
    values (1, 0, p_state)
    on conflict (id) do nothing;

    select jsonb_build_object('state', state, 'version', version)
    into result
    from public.parking_state
    where id = 1;

    return result;
end;
$$;

create or replace function public.save_parking_state(
    p_expected_version bigint,
    p_state jsonb
)
returns jsonb
language plpgsql
security definer
set search_path = ''
as $$
declare
    saved_version bigint;
    current_version bigint;
begin
    -- Pembaruan bersyarat membuat pemeriksaan versi dan penyimpanan berlangsung atomik.
    update public.parking_state
    set state = p_state,
        version = version + 1,
        updated_at = now()
    where id = 1
      and version = p_expected_version
    returning version into saved_version;

    if saved_version is null then
        select version
        into current_version
        from public.parking_state
        where id = 1;

        return jsonb_build_object(
            'saved', false,
            'version', current_version
        );
    end if;

    return jsonb_build_object(
        'saved', true,
        'version', saved_version
    );
end;
$$;

revoke all on function public.initialize_parking_state(jsonb)
    from public, anon, authenticated;
revoke all on function public.save_parking_state(bigint, jsonb)
    from public, anon, authenticated;
grant execute on function public.initialize_parking_state(jsonb) to service_role;
grant execute on function public.save_parking_state(bigint, jsonb) to service_role;
