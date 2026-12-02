USE DB_INFO_GERENCIAIS_FAM;
GO

-- EXEC sp_helptext VW_GI_ATUALIZA_TB_GI_TAB_FATURA

CREATE OR ALTER VIEW VW_GI_ATUALIZA_TB_GI_TAB_FATURA as                                            
                                          
                     
    SELECT DISTINCT                    
                       
                       
   idlan,                
   CODCOLIGADA,                
   IDFAT,                
   isnull(max(IDBAIXA),999999) IDBAIXA,                
   DATAEMISSAO,                
   sum([valor Original]) as [valor Original]  ,                
   descformapagto,NFOUDUP                    
                       
   from (                    
   SELECT DISTINCT idlan,CODCOLIGADA,IDFAT,DATAEMISSAO,DATADEEMISSAO,[valor Original] [valor Original],descformapagto,NFOUDUP  ,classificacao ,IDBAIXA,STATUS_LAN_BAIXA                   
  from OPENQUERY([DTOTVS02],'                                        
  SELECT                  
    flan.idlan                
   ,isnull(FFAT.CODCOLIGADA,1)                   
   ,flan.CODCOLIGADA                                          
   ,isnull(ffat.idboleto,fat.idfat) IDFAT                   
   ,flanbaixa.IDBAIXA as IDBAIXA    
    
    ,case when FAT.STATUSLAN = 1 then 0 else flanBAIXA.STATUS END  as STATUS_LAN_BAIXA    
    
   ,FAT.DATAEMISSAO as DATADEEMISSAO                  
     ,isnull(FLANBAIXA.DATABAIXA,FAT.DATAEMISSAO) as DATAEMISSAO                          
     ,isnull(FLANBAIXA.VALORBAIXA,flan.valorbaixado) [Valor Original] ,                      
  case when tf.descformapagto is null and NFOUDUP = 1 then ''ACORDO FATURADO'' else tf.descformapagto END  descformapagto,                      
  FLAN.NFOUDUP,                      
  case                      
  when FLAN.NFOUDUP = 0 and descformapagto = ''CIELO CREDITO - TEF'' then 1                       
   when FLAN.NFOUDUP = 1 then 1 else 0 END AS CLASSIFICACAO                      
      FROM FLAN WITH (NOLOCK)                                               
   left JOIN FBOLETO as FFAT  WITH (NOLOCK)                                                                 
       ON FFAT.CODCOLIGADA = FLAN.CODCOLIGADA                                                                    
       AND FFAT.IDBOLETO = FLAN.IDBOLETO                                
   left JOIN FLANBAIXA  (NOLOCK)                     
   on FLANBAIXA.IDLAN = FLAN.IDLAN                      
   left join TFORMAPAGTO tf (NOLOCK)                      
   on tf.idformapagto = flanbaixa.idformapagto                      
   left join FFAT as FAT (NOLOCK)                  
   on FAT.IDFAT = FLAN.IDFAT                  
                                          
      WHERE FLAN.NFOUDUP in (1,0)                                
 -- and flanBAIXA.STATUS <> 1                          
    --    and FAT.STATUSlan = 1          
 -- and flan.idlan = ''3860332''    
 ' ) h                                        
 where h.DATAEMISSAO is not null                         
 and h.CLASSIFICACAO = 1                      
 and descformapagto is not null     
  and STATUS_LAN_BAIXA <> 1    
                      
 -- and h.idfat = '7448'                                
        ) t                    
  group by                     
  idlan,codcoligada,idfat                    
  ,descformapagto,NFOUDUP ,DATAEMISSAO 