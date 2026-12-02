USE DB_INFO_GERENCIAIS_FAM;
GO

select distinct
IDACORDO,
codigobarra,
isnull(TELEFONE1,TELEFONE2) as TELEFONE,
CPF,
VALOR_PMT as [VALOR DO ACORDO],
PARCELA as NUMERO_DA_PARCELA,
SITUACAO as [PERFIL (ATIVO OU INATIVO)],
TIPO_CURSO as MODALIDADE,
dt_acordo,
CURSO,
PERIODO as SEMESTRE,
'-' as [DIAS EM ATRASO],
DTVENCIMENTO as [DATA DE VENCIMENTO],
t.ESTADO as UF,
RA,
datediff(year, t.DTNASCIMENTO, getdate()) as IDADE,
SEXO,
case 
when datediff(day,getdate(),t.DTVENCIMENTO)='0'  then 'D-0' + t.IPTE
when datediff(day,getdate(),t.DTVENCIMENTO)='3' then 'D-3'
when datediff(day,getdate(),t.DTVENCIMENTO)='5'  then 'D-5'
else  'D-5_1PARCELA' END
 as PERFIL,
Valor_PMT as 'VALOR EM ABERTO',
case 
when datediff(day,getdate(),t.DTVENCIMENTO)='0'  then 'FAM: E hoje o vencimento da parcela ' +cast(parcela as varchar)+ ' do seu acordo FAM. Para regularizar e so pagar o boleto ' + t.IPTE
when datediff(day,getdate(),t.DTVENCIMENTO)='3' then substring(NOME,1,charindex(' ',NOME,1)) +',Nao esqueca: seu acordo FAM vence ' + convert(varchar,t.DTVENCIMENTO, 103) +'. Realize o pagamento ate a data, fique em dia com a FAM e continue impulsionando seu futuro.'
when datediff(day,getdate(),t.DTVENCIMENTO)='5'  then 'Parabens! Seu acordo FAM foi efetivado com vencimento em ' + convert(varchar,t.DTVENCIMENTO, 103) +  ' - ' +  t.IPTE
else  substring(NOME,1,charindex(' ',NOME,1)) + ',A parcela ' + cast(parcela as varchar) + ' do seu acordo FAM vence em ' + convert(varchar,t.DTVENCIMENTO, 103) + ' . ' + t.IPTE  END as FRASE,
'-' DIAS_ATRASO,
NOME,
getdate() DATA_DA_GERACAO,
'-' as IDBOLETO,
t.STATUSLAN
from  (
select 
p.*,
s.RA,
mat.PERIODO,
mat.tipo_curso,
s.curso,
iif(ina.INATIVA = 1, 'INATIVO','ATIVO') SITUACAO,
s.codigobarra,
s.PARCELA,
s.IDACORDO,
s.Dt_Acordo,
s.DTVENCIMENTO,
datediff(day,getdate(),s.DTVENCIMENTO) as RANGE ,
s.STATUS_ACORDO ,
s.Valor_PMT,
boletos.IPTE,
flan.STATUSLAN
from openquery([DTOTVS02],'select * from [dbo].VW_COLCHAO_QUEBRA (NOLOCK) ')s

inner join openquery([DTOTVS02],'select * from [dbo].ppessoa (NOLOCK) ') p
on p.CPF = s.cpf
left join openquery([DTOTVS02],'select * from [dbo].ZMDSPLETIVOINA (NOLOCK) ') ina
on ina.IDPERLET = s.IDPERLET
inner join TB_BI_MATRICULAS_FAM_GI mat WITH (NOLOCK)
on mat.ra collate Latin1_General_CI_AS = s.RA and s.IDPERLET = mat.idperlet and s.curso collate Latin1_General_CI_AS = mat.curso
 
inner join openquery([DTOTVS02],'select * from [dbo].FACORDOREL WITH (NOLOCK) ') FACORDOREL
on facordorel.IDACORDO = s.IDACORDO
inner join openquery([DTOTVS02],'select * from [dbo].FLAN (NOLOCK) ') FLAN
on flan.IDLAN = facordorel.IDLAN
and facordorel.CLASSIFICACAO = 2 
and month(convert(date,flan.DATAVENCIMENTO,103)) = month(convert(date,getdate(),103))

left join VW_GI_FAM_COB_HITORICO_BOLETOS boletos
on boletos.IDBOLETO = flan.IDBOLETO and 
flan.codigobarra is not null 
and month(convert(date,boletos.DATAVENCIMENTO,103)) = month(convert(date,s.dtvencimento,103))

--where k.ra = 'E0518061'
where flan.codigobarra is not null


and
FLAN.statuslan = 0 and
s.STATUS_ACORDO IN ('Em Andamento','OUTROS')
and 
s.Tipo_Producao in ('PRODUÇÃO TOSCANA')


 
) t
where RANGE in (0,3,5)