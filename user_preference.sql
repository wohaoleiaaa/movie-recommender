USE movie_recommender_db2;

CREATE TABLE IF NOT EXISTS user_preference (
    id INT PRIMARY KEY AUTO_INCREMENT COMMENT '主键ID',
    user_id INT NOT NULL COMMENT '用户ID，关联 user.user_id',
    preferred_genres VARCHAR(255) DEFAULT '' COMMENT '喜欢的电影类型，使用 | 分隔',
    era_preference ENUM('new', 'old', 'all') NOT NULL DEFAULT 'all' COMMENT '年代偏好：new=新电影 old=老电影 all=都可以',
    onboarding_completed TINYINT NOT NULL DEFAULT 0 COMMENT '是否已处理首次偏好引导：0未处理 1已处理',
    create_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    update_time DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    UNIQUE KEY uk_user_preference_user_id (user_id),
    INDEX idx_era_preference (era_preference),
    INDEX idx_onboarding_completed (onboarding_completed),
    CONSTRAINT fk_user_preference_user
        FOREIGN KEY (user_id)
        REFERENCES user(user_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='用户偏好表';
