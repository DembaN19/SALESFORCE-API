Select
CAST(CONCAT(YearGL, '-', RIGHT(CONCAT('00', MonthGL), 2), '-01') AS DATE) PostingDate,
dd.FiscalMonth,
dd.FiscalYear + 1 FiscalYear,
concat(dd.FiscalYear, '-', dd.FiscalYear) LabelFiscalYear,
t1.DocumentNo,
t1.Entity,
t1.AxeBU,
t3.[GroupingCodeBC-CRM] GroupingCodeBC ,
t3.[GroupingCodeBC-CRMName] GroupingCodeBCName,
COALESCE(NULLIF(TRIM(t2.Matricule), ''), 'None') AS Matricule,
CAST(SUM(Amount) AS DECIMAL(18,2)) AS Amount,
coalesce(Upper(t5.Ods), 'None') ServiceOffer,
coalesce(upper(t5.BusinessLine), 'None')    BusinessLine ,
'|' ctrl,
NULLIF(TRIM(t1.CustomerNo), '') AS CustomerNo,
NULLIF(TRIM(t1.SalesPersonCode), '') AS CodeVendeur,
NULLIF(TRIM(t2.Name), '') AS VendeurNom

from database_name.schema_name.MasterGLSales t1
left join database_name.schema_name.DimSalesPerson t2 on t1.SalesPersonCode = t2.No and t1.Entity = t2.Entity
left join database_name.schema_name.DimCustomer t3 on t1.Entity = t3.Entity AND t1.CustomerNo = t3.No
left join database_name.schema_name.DimSalesPersonAdp t4 on t4.Matricule = t2.Matricule
left join database_name.schema_name.MappODS t5 on (t5.Entity = t1.Entity and t5.Bu = t1.AxeBU  AND replace(t1.AxeFAMPROD,'None', '') = isnull(t5.ProductLine,'')  and (t5.GLAccount = '' or t5.GLAccount = t1.GLAccount))
left join database_name.schema_name.DimDate dd
    ON dd.FullDateAlternateKey = CAST(
    CONCAT(t1.YearGL, '-', RIGHT(CONCAT('00', t1.MonthGL), 2), '-01')
    AS DATE
)
where
    t1.DocumentType IN ('invoice','creditmemo')
    and t1.Entity in ('entity1', 'entity2', 'entity3', 'entity4', 'entity5', 'entity6', 'entity7', 'entity8', 'entity9', 'entity10', 'entity11')
and t1.GLAccount like ('70%')
and cast(concat('01-',RIGHT(concat('00', MonthGL),2),'-',YearGL ) as date) >= '01-07-2024'

 
 

group by t1.Entity, YearGL, MonthGL, t1.SalesPersonCode, SalesPersonName, t2.Matricule, t3.[GroupingCodeBC-CRM],
t3.[GroupingCodeBC-CRMName], t2.Name , t4.nom , t4.prenom, t5.Ods, t5.BusinessLine, t1.CustomerNo, AxeBU, dd.FiscalMonth,
dd.FiscalYear, t1.DocumentNo, concat(dd.FiscalYear, '-', dd.FiscalYear+1)
having sum(Amount) <> 0
order by t1.CustomerNo
