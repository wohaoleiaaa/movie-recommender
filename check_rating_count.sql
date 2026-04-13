-- 检查当前数据库中电影的评分人数分布
USE movie_recommender_db2;

-- 查看评分人数的分布情况
SELECT 
    CASE 
        WHEN rating_count = 0 THEN '0人（需要修复）'
        WHEN rating_count >= 1 AND rating_count < 100 THEN '1-99人（权重失衡）'
        WHEN rating_count >= 100 AND rating_count < 1000 THEN '100-999人（正常）'
        ELSE '1000+人（很好）'
    END as rating_range,
    COUNT(*) as movie_count,
    ROUND(AVG(avg_rating), 2) as avg_score
FROM movie
GROUP BY rating_range
ORDER BY FIELD(rating_range, '0人（需要修复）', '1-99人（权重失衡）', '100-999人（正常）', '1000+人（很好）');

-- 查看具体示例
SELECT 
    movie_id,
    title,
    avg_rating,
    rating_count
FROM movie
WHERE rating_count < 100
LIMIT 10;
