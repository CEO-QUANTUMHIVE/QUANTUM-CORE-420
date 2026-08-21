begin;

drop function if exists public.github_webhook_de_app(text,text,text,text,jsonb);
drop function if exists api_quantumcore.github_webhook_de_app(text,text,text,text,jsonb);
drop function if exists quantumcore.github_webhook_de_app(text,text,text,text,jsonb);

commit;
