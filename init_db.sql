-- =============================================
-- 电影推荐系统 - MySQL数据库初始化脚本
-- =============================================

-- 创建数据库（如果不存在）
CREATE DATABASE IF NOT EXISTS movie_recommender_db2 DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

USE movie_recommender_db2;

-- =============================================
-- 1. 用户表 (user)
-- =============================================
DROP TABLE IF EXISTS user;
CREATE TABLE user (
    user_id INT PRIMARY KEY AUTO_INCREMENT COMMENT '用户ID',
    username VARCHAR(50) UNIQUE NOT NULL COMMENT '用户名',
    password VARCHAR(255) NOT NULL COMMENT '密码',
    nickname VARCHAR(50) DEFAULT '新用户' COMMENT '昵称',
    email VARCHAR(100) DEFAULT NULL COMMENT '邮箱',
    avatar VARCHAR(500) DEFAULT NULL COMMENT '头像URL',
    gender TINYINT DEFAULT 0 COMMENT '性别：0未知 1男 2女',
    role TINYINT DEFAULT 0 COMMENT '角色：0普通用户 1管理员',
    status TINYINT DEFAULT 1 COMMENT '状态：0禁用 1正常',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户表';

-- =============================================
-- 2. 电影表 (movie) - 增强版
-- =============================================
DROP TABLE IF EXISTS movie;
CREATE TABLE movie (
    movie_id INT PRIMARY KEY COMMENT '电影ID',
    title VARCHAR(255) NOT NULL COMMENT '电影名称',
    genres VARCHAR(255) DEFAULT NULL COMMENT '电影类型（|分隔）',
    release_date VARCHAR(20) DEFAULT NULL COMMENT '上映年份',
    director VARCHAR(100) DEFAULT NULL COMMENT '导演',
    actors VARCHAR(500) DEFAULT NULL COMMENT '主演（|分隔）',
    description TEXT DEFAULT NULL COMMENT '剧情简介',
    poster_url VARCHAR(500) DEFAULT NULL COMMENT '海报图片URL',
    avg_rating DECIMAL(4,2) DEFAULT 0.00 COMMENT '平均评分',
    rating_count INT DEFAULT 0 COMMENT '评分人数',
    view_count INT DEFAULT 0 COMMENT '浏览次数',
    favorite_count INT DEFAULT 0 COMMENT '收藏次数',
    status TINYINT DEFAULT 1 COMMENT '状态：0下架 1正常',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_genres (genres),
    INDEX idx_avg_rating (avg_rating),
    INDEX idx_release_date (release_date)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='电影表';

-- =============================================
-- 3. 用户评分表 (user_rating)
-- =============================================
DROP TABLE IF EXISTS user_rating;
CREATE TABLE user_rating (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
    user_id INT NOT NULL COMMENT '用户ID',
    movie_id INT NOT NULL COMMENT '电影ID',
    rating DECIMAL(3,1) NOT NULL COMMENT '评分（0.5-10.0）',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '评分时间',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY uk_user_movie (user_id, movie_id),
    INDEX idx_user_id (user_id),
    INDEX idx_movie_id (movie_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户评分表';

-- =============================================
-- 4. 用户收藏表 (user_favorite)
-- =============================================
DROP TABLE IF EXISTS user_favorite;
CREATE TABLE user_favorite (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
    user_id INT NOT NULL COMMENT '用户ID',
    movie_id INT NOT NULL COMMENT '电影ID',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '收藏时间',
    UNIQUE KEY uk_user_movie (user_id, movie_id),
    INDEX idx_user_id (user_id),
    INDEX idx_movie_id (movie_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户收藏表';

-- =============================================
-- 5. 电影评论表 (movie_comment)
-- =============================================
DROP TABLE IF EXISTS movie_comment;
CREATE TABLE movie_comment (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
    user_id INT NOT NULL COMMENT '用户ID',
    movie_id INT NOT NULL COMMENT '电影ID',
    content TEXT NOT NULL COMMENT '评论内容',
    status TINYINT DEFAULT 2 COMMENT '状态：0隐藏 1显示 2待审核',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '评论时间',
    INDEX idx_user_id (user_id),
    INDEX idx_movie_id (movie_id),
    INDEX idx_create_time (create_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='电影评论表';

-- =============================================
-- 6. 用户浏览历史表 (user_history)
-- =============================================
DROP TABLE IF EXISTS user_history;
CREATE TABLE user_history (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
    user_id INT NOT NULL COMMENT '用户ID',
    movie_id INT NOT NULL COMMENT '电影ID',
    view_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '浏览时间',
    INDEX idx_user_id (user_id),
    INDEX idx_movie_id (movie_id),
    INDEX idx_view_time (view_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户浏览历史表';

-- =============================================
-- 7. 电影标签表 (movie_tag)
-- =============================================
DROP TABLE IF EXISTS movie_tag;
CREATE TABLE movie_tag (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
    user_id INT NOT NULL COMMENT '用户ID',
    movie_id INT NOT NULL COMMENT '电影ID',
    tag VARCHAR(100) NOT NULL COMMENT '标签内容',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_movie_id (movie_id),
    INDEX idx_tag (tag)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='电影标签表';

-- =============================================
-- 插入初始化账号
-- 默认初始密码为 ChangeMe123!，登录后请立即修改
-- =============================================
INSERT INTO user (username, password, nickname, role) VALUES 
('admin', 'scrypt:32768:8:1$Wbmb2zOKnKsBJO9E$b9c5b34df8fc06c5dfcf9426c0c62a30498fe19a3e15bba8f71904da688cebf7654134a63aceaf7dbc8b0a2d4f74c69cf5b02eac68f5cc597628aace52c8c4ac', '管理员', 1),
('test', 'scrypt:32768:8:1$eV61YcgaJAAycvbn$3460c380133a4d20c7b64ab4c625cc081f95772c03b4cad23e2e376b9ffbd6b60bff758f97222a836ba054112271486aef47bfd32ec99c3ee46f91984d18cd5f', '测试用户', 0);

-- =============================================
-- 创建视图：电影详情视图（包含评分统计）
-- =============================================
DROP VIEW IF EXISTS v_movie_detail;
CREATE VIEW v_movie_detail AS
SELECT 
    m.*,
    COALESCE(r.avg_rating, 0) as calc_avg_rating,
    COALESCE(r.rating_count, 0) as calc_rating_count
FROM movie m
LEFT JOIN (
    SELECT movie_id, 
           ROUND(AVG(rating), 2) as avg_rating, 
           COUNT(*) as rating_count
    FROM user_rating 
    GROUP BY movie_id
) r ON m.movie_id = r.movie_id;

SELECT '数据库初始化完成!' as message;
