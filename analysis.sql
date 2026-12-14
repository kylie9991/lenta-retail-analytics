-- sales in RUB billions. Compare the same quarter, never adjacent quarters.
CREATE VIEW metrics AS
WITH paired AS (
 SELECT a.*, b.retail_bn AS prior, b.stores AS prior_stores,
        a.retail_bn-b.retail_bn AS delta,
        100.0*(a.retail_bn/b.retail_bn-1) AS growth,
        a.traffic*a.ticket/100.0 AS interaction,
        a.lfl-lag(a.lfl) OVER (PARTITION BY a.segment ORDER BY a.period) AS lfl_change
 FROM source a LEFT JOIN source b ON b.segment=a.segment AND b.period=a.period-10
)
SELECT *,round(lfl-traffic-ticket-interaction,4) AS rounding_pp,
       round(growth-lfl,2) AS gap_pp
FROM paired;

-- Reconcile formats to group. The residual contains smaller formats and rounding.
CREATE VIEW contribution AS
WITH parts AS (
 SELECT period,segment,delta FROM metrics WHERE segment!='Группа' AND prior IS NOT NULL
 UNION ALL
 SELECT period,'Остальные',sum(CASE WHEN segment='Группа' THEN delta ELSE -delta END)
 FROM metrics WHERE prior IS NOT NULL GROUP BY period
)
SELECT p.period,p.segment,round(p.delta,2) AS change_bn,
 round(100*p.delta/g.delta,2) AS share_pct,round(100*p.delta/g.prior,2) AS contribution_pp,
 rank() OVER(PARTITION BY p.period ORDER BY p.delta DESC) AS position
FROM parts p JOIN metrics g ON g.period=p.period AND g.segment='Группа';
