-- Run this in your Supabase SQL editor at supabase.com/dashboard

create table if not exists issues (
  id          uuid primary key default gen_random_uuid(),
  source      text not null, -- 'seeclickfix' | 'reddit' | 'curated'
  external_id text,          -- SeeClickFix issue id or Reddit post id
  external_url text,
  title       text not null,
  description text,
  category    text not null, -- see CATEGORIES below
  lat         float8 not null,
  lng         float8 not null,
  vote_count  int4 default 0,
  created_at  timestamptz default now()
);

-- categories: bike_lane | pothole | pedestrian | signage | visibility | traffic_light | other

create table if not exists votes (
  id         uuid primary key default gen_random_uuid(),
  issue_id   uuid references issues(id) on delete cascade,
  device_id  text not null,
  created_at timestamptz default now(),
  unique(issue_id, device_id)
);

-- RPC to safely increment vote count
create or replace function increment_vote(row_id uuid)
returns void language sql security definer as $$
  update issues set vote_count = vote_count + 1 where id = row_id;
$$;

-- Enable Row Level Security but allow public reads and inserts
alter table issues enable row level security;
alter table votes  enable row level security;

create policy "Public read issues"  on issues for select using (true);
create policy "Public read votes"   on votes  for select using (true);
create policy "Public insert votes" on votes  for insert with check (true);
