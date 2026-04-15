-- =============================================
-- 电影观看来源表
-- 手动维护电影可观看平台入口
-- =============================================

USE movie_recommender_db2;

CREATE TABLE IF NOT EXISTS movie_watch_source (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
    movie_id INT NOT NULL COMMENT '电影ID，关联 movie.movie_id',
    platform_name VARCHAR(100) NOT NULL COMMENT '平台名称，例如 哔哩哔哩、腾讯视频、优酷、爱奇艺',
    platform_url VARCHAR(500) NOT NULL COMMENT '平台链接，可以是具体片页、搜索页或平台官网',
    source_type VARCHAR(20) NOT NULL DEFAULT 'search' COMMENT '来源类型：watch直接播放页 search平台搜索页 homepage平台官网',
    note VARCHAR(255) DEFAULT NULL COMMENT '备注，例如 会员可看、可在平台内搜索片名',
    sort_order INT NOT NULL DEFAULT 0 COMMENT '排序值，越小越靠前',
    status TINYINT NOT NULL DEFAULT 1 COMMENT '状态：0停用 1启用',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY uk_movie_platform_url (movie_id, platform_name, platform_url),
    INDEX idx_movie_status (movie_id, status),
    INDEX idx_movie_sort (movie_id, sort_order),
    CONSTRAINT fk_watch_source_movie
        FOREIGN KEY (movie_id)
        REFERENCES movie(movie_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='电影观看来源表';

-- 示例数据：请将 movie_id 替换成你数据库里真实存在的电影ID后再执行
-- INSERT INTO movie_watch_source
-- (movie_id, platform_name, platform_url, source_type, note, sort_order, status)
-- VALUES
-- (123, '哔哩哔哩', 'https://search.bilibili.com/all?keyword=电影名', 'search', '可在平台内搜索片名', 10, 1),
-- (123, '腾讯视频', 'https://v.qq.com/x/search/?q=电影名', 'search', '片源可能随地区和版权变化', 20, 1);
