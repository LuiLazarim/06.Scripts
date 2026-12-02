SELECT * FROM OPENQUERY([DTOTVS02],'
WITH DOCSALUNO          
AS          
(          
SELECT           
  RA,          
  COALESCE(RECMODIFIEDON, RECCREATEDON) AS ALTERDATADOC,          
        MAX(CASE WHEN CODDOCUMENTO IN (1,2)  AND STATUS = 3 THEN 1 ELSE 0 END) AS RgCpf,          
        MAX(CASE WHEN CODDOCUMENTO = 3   AND STATUS = 3 THEN 1 ELSE 0 END) AS ComprovanteResidencia,          
        MAX(CASE WHEN CODDOCUMENTO = 19  AND STATUS = 3 THEN 1 ELSE 0 END) AS CertidaoNascimentoOuCasamento,          
        MAX(CASE WHEN CODDOCUMENTO = 4   AND STATUS = 3 THEN 1 ELSE 0 END) AS HistoricoEscolarEnsinoMedio,          
        MAX(CASE WHEN CODDOCUMENTO = 7   AND STATUS = 3 THEN 1 ELSE 0 END) AS HistoricoEnsinoSuperior,          
        MAX(CASE WHEN CODDOCUMENTO = 8   AND STATUS = 3 THEN 1 ELSE 0 END) AS Diploma,          
        MAX(CASE WHEN CODDOCUMENTO = 5   AND STATUS = 3 THEN 1 ELSE 0 END) AS CertificadoConclusaoEnsinoMedio,          
        MAX(CASE WHEN CODDOCUMENTO = 6   AND STATUS = 3 THEN 1 ELSE 0 END) AS FotoRecente,          
        MAX(CASE WHEN CODDOCUMENTO = 10  AND STATUS = 3 THEN 1 ELSE 0 END) AS RgCpfResponsavelMenor,          
        MAX(CASE WHEN CODDOCUMENTO = 18  AND STATUS = 3 THEN 1 ELSE 0 END) AS ContratoPrestacaoServicos,          
        MAX(CASE WHEN CODDOCUMENTO = 20  AND STATUS = 3 THEN 1 ELSE 0 END) AS RgCpfResponsavelFinanceiro,          
        MAX(CASE WHEN CODDOCUMENTO = 21  AND STATUS = 3 THEN 1 ELSE 0 END) AS BoletimIndividualDoEnem,          
        MAX(CASE WHEN CODDOCUMENTO = 22  AND STATUS = 3 THEN 1 ELSE 0 END) AS AnaliseCurricularAssinadaDatada,          
        MAX(CASE WHEN CODDOCUMENTO = 23  AND STATUS = 3 THEN 1 ELSE 0 END) AS CertificadoConclusaoEnsinoSuperior,          
        MAX(CASE WHEN CODDOCUMENTO = 24  AND STATUS = 3 THEN 1 ELSE 0 END) AS HistoricoGraduacaoMedicina,          
        MAX(CASE WHEN CODDOCUMENTO = 25  AND STATUS = 3 THEN 1 ELSE 0 END) AS RequerimentoRetomada,          
        MAX(CASE WHEN CODDOCUMENTO = 26  AND STATUS = 3 THEN 1 ELSE 0 END) AS RedacaoProva,          
        MAX(CASE WHEN CODDOCUMENTO = 32  AND STATUS = 3 THEN 1 ELSE 0 END) AS DocIdentifFotoRespFinanceiro,          
  CASE           
            WHEN SUM(CASE WHEN STATUS = 0 OR DTENTREGA IS NULL THEN 1 ELSE 0 END) > 0           
            THEN 0 ELSE 1           
        END AS DocEntregues,      
  ROW_NUMBER() OVER (ORDER BY COALESCE(RECMODIFIEDON, RECCREATEDON) DESC) AS ROW      
FROM SDOCALUNO WITH(NOLOCK) WHERE CODCOLIGADA = 1  GROUP BY RA, COALESCE(RECMODIFIEDON, RECCREATEDON)           
),  
TABELAALUNOS  
AS  
(            
SELECT                 
   UPPER (CASE WHEN PPESSOA.NOMESOCIAL <> PPESSOA.NOME THEN PPESSOA.NOMESOCIAL ELSE PPESSOA.NOME END)          AS LastName                
, PPESSOA.CODUSUARIO                              AS CodigoUsuario                
, PPESSOA.CPF                                AS CpfTitular                
, NULL                                  AS Serie              
, NULL                                  AS EnsinoMedioEja                
, PPESSOA.DTNASCIMENTO                              AS DTNASCIMENTO                
, LOWER (PPESSOA.EMAIL)                              AS Email                
, CONCAT(''55'', REPLACE (ISNULL(PPESSOA.TELEFONE2, PPESSOA.TELEFONE1),'' '',''''))                          AS MobilePhone                
, CONCAT(''55'', REPLACE (PPESSOA.TELEFONE1,'' '',''''))                          AS Phone                
, 1                                  AS AceiteTermosLgpd                
, UPPER (PPESSOA.CIDADE)                             AS MailingCity                
, ''BR''                              AS MailingCountry                
, PPESSOA.CEP                                AS MailingPostalCode                
, UPPER (PPESSOA.ESTADO)                             AS MailingState                
, UPPER (PPESSOA.RUA + '', '' + ISNULL (PPESSOA.NUMERO,'''') + '', '' + ISNULL (PPESSOA.COMPLEMENTO,'''') + '', '' + ISNULL (PPESSOA.BAIRRO,''''))  AS MailingStreet                
, UPPER (FCFO.NOME)                               AS ResponsavelFinanceiro                
, REPLACE (REPLACE ( REPLACE (FCFO.CGCCFO,''.'',''''),''-'',''''),''/'','''')                   AS CpfResponsavelFinanceiro                
, CONCAT(''55'', REPLACE (FCFO.TELEFONE,'' '',''''))                           AS TelefoneFinanceiro          
, LOWER (FCFO.EMAIL)                              AS EMailFinanceiro                
, UPPER (RESP_ACAD.NOME)                       AS ResponsavelAcademico                
, RESP_ACAD.CPF                                AS CpfResponsavelAcademico                 
, CASE WHEN FCFOCOMPL.STATUSJUR IS NOT NULL THEN 1 ELSE 0 END                    AS StatusJuridico                
, SALUNO.RA               
, ISNULL(RgCpf, 0) AS RgCpf          
, ISNULL(ComprovanteResidencia, 0) AS ComprovanteResidencia          
, ISNULL(CertidaoNascimentoOuCasamento, 0) AS CertidaoNascimentoOuCasamento          
, ISNULL(HistoricoEscolarEnsinoMedio, 0) AS HistoricoEscolarEnsinoMedio          
, ISNULL(HistoricoEnsinoSuperior, 0) AS HistoricoEnsinoSuperior          
, ISNULL(Diploma, 0) AS Diploma          
, ISNULL(CertificadoConclusaoEnsinoMedio, 0) AS CertificadoConclusaoEnsinoMedio          
, ISNULL(FotoRecente, 0) AS FotoRecente          
, ISNULL(RgCpfResponsavelMenor, 0) AS RgCpfResponsavelMenor          
, ISNULL(ContratoPrestacaoServicos, 0) AS ContratoPrestacaoServicos          
, ISNULL(RgCpfResponsavelFinanceiro, 0) AS RgCpfResponsavelFinanceiro          
, ISNULL(BoletimIndividualDoEnem, 0) AS BoletimIndividualDoEnem          
, ISNULL(AnaliseCurricularAssinadaDatada, 0) AS AnaliseCurricularAssinadaDatada          
, ISNULL(CertificadoConclusaoEnsinoSuperior, 0) AS CertificadoConclusaoEnsinoSuperior          
, ISNULL(HistoricoGraduacaoMedicina, 0) AS HistoricoGraduacaoMedicina          
, ISNULL(RequerimentoRetomada, 0) AS RequerimentoRetomada          
, ISNULL(RedacaoProva, 0) AS RedacaoProva          
, ISNULL(DocIdentifFotoRespFinanceiro, 0) AS DocIdentifFotoRespFinanceiro          
, ISNULL(DocEntregues, 0) AS DocEntregues        
, ROW_NUMBER() OVER (PARTITION BY PPESSOA.CPF ORDER BY SALUNO.RA DESC) AS ROWNUMBER    
FROM                
SALUNO (NOLOCK)                
INNER JOIN PPESSOA (NOLOCK) ON                 
PPESSOA.CODIGO = SALUNO.CODPESSOA                
LEFT JOIN FCFO (NOLOCK) ON                 
SALUNO.CODCOLCFO = FCFO.CODCOLIGADA AND                 
SALUNO.CODCFO = FCFO.CODCFO                
LEFT JOIN PPESSOA RESP_ACAD (NOLOCK) ON                 
RESP_ACAD.CODIGO = SALUNO.CODPESSOARACA                
LEFT JOIN FCFOCOMPL (NOLOCK) ON                 
FCFOCOMPL.CODCOLIGADA = FCFO.CODCOLIGADA AND                 
FCFOCOMPL.CODCFO = FCFO.CODCFO              
LEFT JOIN DOCSALUNO WITH(NOLOCK) ON          
DOCSALUNO.RA = SALUNO.RA          
WHERE SALUNO.CODCOLIGADA = 1  
AND     
(  
   COALESCE(ALTERDATADOC, SALUNO.RECMODIFIEDON) > DATEADD(DAY,-1,GETDATE())        
  OR  COALESCE(PPESSOA.RECMODIFIEDON, PPESSOA.RECCREATEDON) > DATEADD(DAY,-1,GETDATE())        
  OR  COALESCE(RESP_ACAD.RECMODIFIEDON, RESP_ACAD.RECCREATEDON) > DATEADD(DAY,-1,GETDATE())        
  OR  COALESCE(FCFO.RECMODIFIEDON, FCFO.RECCREATEDON) > DATEADD(DAY,-1,GETDATE())  
)   
)  
SELECT * FROM TABELAALUNOS  
WHERE ROWNUMBER = 1
')