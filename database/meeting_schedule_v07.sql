create table err_business.meeting_schedule (
 owner integer primary key references err_business.accounts(id),
 enabled integer not null check(enabled in (0,1)),
 brief text not null check(length(brief)<=900 and (enabled=0 or length(trim(brief))>0)),
 interval_seconds integer not null check(interval_seconds in (86400,604800)),
 next_run bigint not null check(next_run>=0)
);
create index meeting_schedule_due_idx on err_business.meeting_schedule(next_run) where enabled=1;
alter table err_business.meeting_schedule enable row level security;
revoke all on err_business.meeting_schedule from public,anon,authenticated;
grant select,insert,update,delete on err_business.meeting_schedule to err_business_runtime;
create policy backend_only on err_business.meeting_schedule to err_business_runtime using (true) with check (true);
