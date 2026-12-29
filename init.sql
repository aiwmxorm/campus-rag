CREATE TABLE IF NOT EXISTS documents (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  filename VARCHAR(255),
  file_path VARCHAR(500),
  file_size BIGINT,
  domain_tag VARCHAR(50),
  source_type VARCHAR(20),
  source_url VARCHAR(500),
  parse_status VARCHAR(20) DEFAULT 'pending',
  chunk_count INT DEFAULT 0,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS document_chunks (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  doc_id BIGINT,
  chunk_index INT,
  page_no INT,
  content TEXT,
  chroma_id VARCHAR(100)
);

CREATE TABLE IF NOT EXISTS qa_logs (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  user_id BIGINT,
  question TEXT,
  answer TEXT,
  citations JSON,
  latency_ms INT,
  low_recall BOOLEAN DEFAULT FALSE,
  created_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS analytics_results (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  job_type VARCHAR(50),
  result_json JSON,
  run_at DATETIME DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS users (
  id BIGINT PRIMARY KEY AUTO_INCREMENT,
  username VARCHAR(50) UNIQUE,
  password_hash VARCHAR(200),
  role VARCHAR(20) DEFAULT 'user'
);

INSERT IGNORE INTO users (username, password_hash, role) VALUES ('admin', 'admin123', 'admin');
INSERT IGNORE INTO users (username, password_hash, role) VALUES ('student', '123456', 'user');