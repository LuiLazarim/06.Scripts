USE DB_INFO_GERENCIAIS_FAM;
GO

--EXEC sp_helptext PRC_GI_FAT_CONTROLE

CREATE OR ALTER PROCEDURE PRC_GI_FAT_CONTROLE AS
BEGIN
	truncate table FAT_CONTROLE_2025                  
	insert into FAT_CONTROLE_2025                  
                  
	 SELECT DISTINCT * FROM OPENQUERY([DTOTVS02],'                  
	 SELECT               
	 FAT_CONTROLE.CODCOLIGADA,              
	 LAN_CONTROLE.IDLAN  ,          
	 case when LAN_CONTROLE.NFOUDUP  = 0 and tf.descformapagto = ''CIELO CREDITO - TEF'' then 1 else LAN_CONTROLE.NFOUDUP END NFOUDUP,        
	  FLANBAIXA.IDBAIXA        
		  FROM FBOLETO FAT_CONTROLE WITH (NOLOCK) INNER JOIN                         
	   FLAN LAN_CONTROLE WITH (NOLOCK)                                              
		   ON FAT_CONTROLE.CODCOLIGADA = LAN_CONTROLE.CODCOLIGADA                                              
		   AND FAT_CONTROLE.IDBOLETO = LAN_CONTROLE.IDBOLETO          
		   inner JOIN FLANBAIXA                  
	   on FLANBAIXA.IDLAN = LAN_CONTROLE.IDLAN                  
	   inner join TFORMAPAGTO tf                  
	   on tf.idformapagto = flanbaixa.idformapagto    and tf.codcoligada = 1         
	   WHERE LAN_CONTROLE.NFOUDUP in(1,0)          
	  --  and LAN_CONTROLE.idlan = ''4145817''        
               
		  ')   h              
          
              
          
	 delete from FAT_CONTROLE_2025          
	 where FAT_CONTROLE_2025.NFOUDUP = 0 
END