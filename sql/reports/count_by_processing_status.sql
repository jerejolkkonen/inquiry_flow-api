SELECT processing_status, COUNT(*)
FROM inquiries
GROUP BY processing_status
ORDER BY processing_status;