-- Enable UUID extension
create extension if not exists "uuid-ossp";

-- 1. USERS Table (Public Profile)
create table public.users (
  id uuid not null references auth.users(id) on delete cascade primary key,
  full_name text,
  phone text,
  role text default 'user' check (role in ('user', 'admin')),
  created_at timestamptz default now()
);

-- Enable RLS
alter table public.users enable row level security;

-- Policies for Users
create policy "Users can view own profile" on public.users
  for select using (auth.uid() = id);

create policy "Users can update own profile" on public.users
  for update using (auth.uid() = id);

-- Trigger to create profile on signup
create or replace function public.handle_new_user()
returns trigger as $$
begin
  insert into public.users (id, full_name, phone, role)
  values (
    new.id,
    new.raw_user_meta_data->>'full_name',
    new.phone,
    'user'
  );
  return new;
end;
$$ language plpgsql security definer;

create trigger on_auth_user_created
  after insert on auth.users
  for each row execute procedure public.handle_new_user();


-- 2. MISSIONS Table
create table public.missions (
    id uuid default gen_random_uuid() primary key,
    owner_id uuid references public.users(id) not null,
    title text,
    status text check (status in ('pending', 'processing', 'completed', 'failed')),
    input_image_url text,
    result_json jsonb,
    created_at timestamptz default now()
);

-- Enable RLS
alter table public.missions enable row level security;

-- Policies for Missions
create policy "Users can view own missions" on public.missions
  for select using (auth.uid() = owner_id);

create policy "Users can insert own missions" on public.missions
  for insert with check (auth.uid() = owner_id);
  
create policy "Admins can view all missions" on public.missions
  for select using (
    exists (select 1 from public.users where id = auth.uid() and role = 'admin')
  );


-- 3. ARTIFACTS Table
create table public.artifacts (
    id uuid default gen_random_uuid() primary key,
    mission_id uuid references public.missions(id) on delete cascade not null,
    type text,
    url text,
    content text,
    created_at timestamptz default now()
);

-- Enable RLS
alter table public.artifacts enable row level security;

-- Policies for Artifacts
create policy "Users can view artifacts of own missions" on public.artifacts
  for select using (
    exists (select 1 from public.missions where id = mission_id and owner_id = auth.uid())
  );
