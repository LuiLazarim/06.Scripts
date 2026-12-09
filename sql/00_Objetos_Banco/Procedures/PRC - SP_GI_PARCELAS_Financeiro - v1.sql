USE DB_INFO_GERENCIAIS_FAM;
GO

--EXEC SP_HELPTEXT SP_GI_PARCELAS_Financeiro

CREATE OR ALTER PROCEDURE SP_GI_PARCELAS_Financeiro AS                           
BEGIN               
        
truncate table  TB_PARCELAS_INFO_GER                                 
insert into TB_PARCELAS_INFO_GER  
                               
            select      distinct           
                   
   CURSO,                
CODPERLET,                
IDPERLET ,            
RA,                
NOME,                
CODCLIFOR,                
CLIFOR,                
CODCONTRATO,                
PARCELA,                
DTVENCIMENTO,                
TIPOPARCELA,                
CODTDO,                
IDLAN,                
FORMADEPAGAMENTO,                
VALORORIGINAL,                
DOCUMENTO,                
STATUS_LCTO,                
CODPLANOPGTO,                
VALORD9,                
VALORBAIXA,                
VALOROP4,                
PERC4,                
VALOROP7,                
PERC7,                
CODFILIAL,                
MATRICULA,                
BAIXA,                
DATA_ATUALIZACAO,          
PERIODO_MAT,          
CODCCUSTO,        
IDHABILITACAOFILIAL        
                   
                   
   from (                                                                  
    SELECT DISTINCT SCURSO.NOME                              AS CURSO,                              
                    SPLETIVO.CODPERLET,                
       SALUNO.RA,                              
                    PPESSOA.NOME                              
                    /*,PPESSOA.CPF */                              
                    ,                              
                    FLAN.CODCFO                              AS CODCLIFOR,                              
                    FCFO.NOME                                AS CLIFOR,                              
                    SCONTRATO.CODCONTRATO,                              
                    SPARCELA.PARCELA,                              
                    SPARCELA.DTVENCIMENTO,                              
                    SPARCELA.TIPOPARCELA,                              
                    FLAN.CODTDO,                              
                    FLAN.IDLAN,                              
        tf.DESCFORMAPAGTO                      AS FORMADEPAGAMENTO,                              
                    FLAN.VALORORIGINAL,                              
                    FTDO.DESCRICAO                           AS DOCUMENTO,                              
                    CASE                              
                      WHEN FLAN.STATUSLAN = 0 THEN 'EM ABERTO'                              
                      WHEN FLAN.STATUSLAN = 1 THEN 'BAIXADO'                              
                      WHEN FLAN.STATUSLAN = 2 THEN 'CANCELADO'                              
                      WHEN FLAN.STATUSLAN = 3 THEN 'BAIXADO POR ACORDO'                              
                      WHEN FLAN.STATUSLAN = 4 THEN 'BAIXADO PARCIALMENTE'                              
                      ELSE ''                              
                    END                                      AS STATUS_LCTO,                              
                    SCONTRATO.CODPLANOPGTO,                              
                    TABELAPRECO.VALORD9,                              
                    FLANBAIXA.VALORBAIXA,                              
                    FLAN.VALOROP4,                              
                    FLAN.VALOROP4 * 100 / FLAN.VALORORIGINAL AS PERC4,                              
                    FLAN.VALOROP7,                              
                    FLAN.VALOROP7 * 100 / FLAN.VALORORIGINAL AS PERC7,                              
                    SCONTRATO.CODFILIAL,                              
                    SSTATUS.DESCRICAO AS 'MATRICULA',                              
                    FLAN.DATABAIXA AS 'BAIXA' ,                  
     FLANBAIXA.DATACANCELBAIXA,           
     getdate() as DATA_ATUALIZACAO   ,              
  SPLETIVO.IDPERLET as IDPERLET   ,          
  SMATRICPL.PERIODO as PERIODO_MAT,          
  FLAN.CODCCUSTO   ,        
  SHABILITACAOFILIAL.IDHABILITACAOFILIAL        
    FROM   DTOTVS01.CKGWZO_170332_RM_PD.DBO.SALUNO  WITH (NOLOCK)                 
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.PPESSOA  WITH (NOLOCK)                              
             ON SALUNO.CODPESSOA = PPESSOA.CODIGO                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.SCONTRATO  WITH (NOLOCK)                              
             ON SALUNO.RA = SCONTRATO.RA                              
                AND SALUNO.CODCOLIGADA = SCONTRATO.CODCOLIGADA                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.SPARCELA  WITH (NOLOCK)                          
             ON SCONTRATO.RA = SPARCELA.RA                              
                AND SCONTRATO.CODCONTRATO = SPARCELA.CODCONTRATO                              
                AND SCONTRATO.IDPERLET = SPARCELA.IDPERLET                              
    AND SPARCELA.CODCOLIGADA = SCONTRATO.CODCOLIGADA                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.SLAN  WITH (NOLOCK)                              
   ON SPARCELA.IDPARCELA = SLAN.IDPARCELA                              
                AND SLAN.CODCOLIGADA = SPARCELA.CODCOLIGADA                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.FLAN  WITH (NOLOCK)                              
             ON SLAN.IDLAN = FLAN.IDLAN                 
                AND FLAN.CODCOLIGADA = SLAN.CODCOLIGADA                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.FCFO  WITH (NOLOCK)                              
             ON FLAN.CODCFO = FCFO.CODCFO                              
                AND FCFO.CODCOLIGADA = FLAN.CODCOLCFO                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.SMATRICPL  WITH (NOLOCK)                              
             ON SCONTRATO.IDPERLET = SMATRICPL.IDPERLET                              
                AND SCONTRATO.IDHABILITACAOFILIAL = SMATRICPL.IDHABILITACAOFILIAL                              
 AND SCONTRATO.RA = SMATRICPL.RA                              
                AND SMATRICPL.CODCOLIGADA = SCONTRATO.CODCOLIGADA                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.SSTATUS  WITH (NOLOCK)                              
             ON SSTATUS.CODCOLIGADA = SMATRICPL.CODCOLIGADA                              
                AND SSTATUS.CODSTATUS = SMATRICPL.CODSTATUS                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.SHABILITACAOFILIAL  WITH (NOLOCK)                              
             ON SMATRICPL.IDHABILITACAOFILIAL = SHABILITACAOFILIAL.IDHABILITACAOFILIAL                              
                AND SHABILITACAOFILIAL.CODCOLIGADA = SMATRICPL.CODCOLIGADA                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.SCURSO  WITH (NOLOCK)                              
             ON SHABILITACAOFILIAL.CODCURSO = SCURSO.CODCURSO                              
                AND SHABILITACAOFILIAL.CODCOLIGADA = SCURSO.CODCOLIGADA                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.FTDO  WITH (NOLOCK)                              
             ON FLAN.CODTDO = FTDO.CODTDO                              
                AND FLAN.CODCOLIGADA = FTDO.CODCOLIGADA                              
           INNER JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.SPLETIVO  WITH (NOLOCK)                              
             ON SMATRICPL.IDPERLET = SPLETIVO.IDPERLET                              
                AND SPLETIVO.CODCOLIGADA = SMATRICPL.CODCOLIGADA                              
           LEFT JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.SBOLSAALUNO  WITH (NOLOCK)              
             ON SCONTRATO.RA = SBOLSAALUNO.RA                              
                AND SCONTRATO.CODCONTRATO = SBOLSAALUNO.CODCONTRATO                              
                AND SCONTRATO.IDPERLET = SBOLSAALUNO.IDPERLET                       
                AND SBOLSAALUNO.CODCOLIGADA = SCONTRATO.CODCOLIGADA                              
                AND SBOLSAALUNO.DESCONTO <> '100.00'                              
                AND SBOLSAALUNO.TIPODESC = 'P'                              
           LEFT JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.FLANBAIXA  WITH (NOLOCK)                              
             ON FLANBAIXA.IDLAN = FLAN.IDLAN                              
                AND FLANBAIXA.CODCOLIGADA = FLAN.CODCOLIGADA                              
           LEFT JOIN DTOTVS01.CKGWZO_170332_RM_PD.DBO.ZMDCMPSPARC01 TABELAPRECO  WITH (NOLOCK)                              
             ON SCONTRATO.CODPLANOPGTO = TABELAPRECO.CODPLANOPGTO                              
                AND TABELAPRECO.CODSERVIÇO = SPARCELA.CODSERVICO                              
                AND TABELAPRECO.CODPARCELA = SPARCELA.PARCELA                              
                AND TABELAPRECO.ID = SCONTRATO.IDPERLET                              
                AND SCONTRATO.TIPOCONTRATO = 'P'                              
       left join DTOTVS01.CKGWZO_170332_RM_PD.DBO.TFFORMAPAGTO tf                              
          on tf.IDFORMAPAGTO = FLANBAIXA.IDFORMAPAGTO                              
       AND FLANBAIXA.CODCOLIGADA = tf.CODCOLIGADA                              
   WHERE  SPARCELA.TIPOPARCELA IN ( 'P', 'E','A' )                              
           AND FLAN.CODTDO IN ( '0019', '0020', '0041', '0044',                              
                                '0007', '1000', '1001', '1002',                              
                                '0507', '0531', '0544', '0511',                              
  '0512', '0031', '0607', '0631',                               
           '0644','0607','0641','0051','0541',                              
           '0050','0010','0042')                              
          -- AND SPARCELA.PARCELA =:PLN_$B$2 ,                            
    AND SPLETIVO.CODPERLET like '%2024%'                         
           OR SPLETIVO.CODPERLET like '%2023%'              
     OR SPLETIVO.CODPERLET like '%2025%'         
     OR SPLETIVO.CODPERLET like '%2022%'     
       OR SPLETIVO.CODPERLET like '%2026%'
       OR SPLETIVO.CODPERLET like '%2027%'          
           AND FLAN.CODCFO NOT IN ( 'F00002', 'A39283' )                              
           AND FLAN.STATUSLAN not in('2')                              
           AND FLANBAIXA.DATACANCELBAIXA IS NULL                    
     and flan.DATACANCELBAIXA is null   ) t                
  where t.DATACANCELBAIXA IS NULL                
  --and t.dtvencimento = '2024-11-09 00:00:00.000'          
--  and t.RA = 'E0545499'                
    ORDER  BY 1,                              
              4                                     
 END 