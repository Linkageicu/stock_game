CREATE DATABASE IF NOT EXISTS `stock_game`
  DEFAULT CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `stock_game`;

CREATE TABLE IF NOT EXISTS `stock_info` (
  `symbol` VARCHAR(16) NOT NULL,
  `name` VARCHAR(128) NOT NULL DEFAULT '-',
  `sector` VARCHAR(128) NOT NULL DEFAULT '-',
  `price` DECIMAL(14,4) NULL,
  `change_pct` DECIMAL(10,4) NULL,
  `info_json` JSON NULL,
  `updated_at` DATETIME NOT NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`symbol`),
  KEY `idx_stock_info_name` (`name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `stock_history` (
  `symbol` VARCHAR(16) NOT NULL,
  `trade_date` DATE NOT NULL,
  `open` DECIMAL(14,4) NULL,
  `high` DECIMAL(14,4) NULL,
  `low` DECIMAL(14,4) NULL,
  `close` DECIMAL(14,4) NULL,
  `volume` BIGINT NULL,
  `amount` DECIMAL(20,4) NULL,
  `amplitude` DECIMAL(10,4) NULL,
  `change_pct` DECIMAL(10,4) NULL,
  `change_amount` DECIMAL(14,4) NULL,
  `turnover` DECIMAL(10,4) NULL,
  `extra_json` JSON NULL,
  `created_at` DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`symbol`, `trade_date`),
  KEY `idx_stock_history_date` (`trade_date`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE IF NOT EXISTS `stock_updates` (
  `symbol` VARCHAR(16) NOT NULL,
  `updated_at` DATETIME NOT NULL,
  `data_count` INT NOT NULL DEFAULT 0,
  `latest_date` DATE NULL,
  PRIMARY KEY (`symbol`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
