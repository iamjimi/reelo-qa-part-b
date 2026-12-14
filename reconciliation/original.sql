SELECT SUM(o.amount) AS ai_revenue
FROM orders o
JOIN attributions a ON a.order_id = o.order_id
WHERE o.merchant_id = 101
  AND o.created_at >= '2026-09-01'
  AND o.created_at < '2026-10-01';
