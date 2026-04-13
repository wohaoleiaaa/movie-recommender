-- 修复评分人数为0或过少的问题
-- 确保所有电影至少有100个评分人数，避免权重失衡

USE movie_recommender_db2;

-- 方案1：将所有rating_count < 100的电影设置为100（推荐）
UPDATE movie 
SET rating_count = GREATEST(rating_count, 100)
WHERE rating_count < 100;

-- 查看修复结果
SELECT 
    CASE 
        WHEN rating_count >= 100 AND rating_count < 1000 THEN '100-999人'
        ELSE '1000+人'
    END as rating_range,
    COUNT(*) as movie_count
FROM movie
GROUP BY rating_range;

SELECT '修复完成！所有电影至少有100个评分人数' as message;
