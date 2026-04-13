-- 修复评分字段，支持10分制
-- DECIMAL(3,1) 表示最多3位数字，1位小数，范围 0.0 - 99.9
-- DECIMAL(4,2) 表示最多4位数字，2位小数，范围 0.00 - 99.99

USE movie_recommender_db2;

-- 修改用户评分表的rating字段
ALTER TABLE user_rating 
MODIFY COLUMN rating DECIMAL(3,1) NOT NULL COMMENT '评分（0.5-10.0）';

-- 修改电影表的avg_rating字段
ALTER TABLE movie 
MODIFY COLUMN avg_rating DECIMAL(4,2) DEFAULT 0.00 COMMENT '平均评分';

-- 验证修改
DESCRIBE user_rating;
DESCRIBE movie;

SELECT '评分字段修改完成！现在支持10分制' as message;
