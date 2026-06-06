-- =====================================================================
-- Esquema + dados iniciais — Clínica Odontológica (Grupo 4, PRO3151)
-- Executado na primeira subida do contêiner do banco.
-- =====================================================================

CREATE TABLE IF NOT EXISTS funcionarios (
    func_id     SERIAL PRIMARY KEY,
    nome        VARCHAR(100) NOT NULL,
    email       VARCHAR(150) UNIQUE NOT NULL,
    senha_hash  VARCHAR(255) NOT NULL,
    papel       VARCHAR(20)  NOT NULL,
    CONSTRAINT ck_papel CHECK (papel IN ('dentista','secretaria'))
);

CREATE TABLE IF NOT EXISTS pacientes (
    paciente_id      SERIAL PRIMARY KEY,
    nome             VARCHAR(100) NOT NULL,
    cpf              VARCHAR(11)  UNIQUE NOT NULL,
    telefone         VARCHAR(20),
    anamnese         TEXT NOT NULL,
    ultima_consulta  VARCHAR(10),
    procedimento     VARCHAR(50),
    dentista         VARCHAR(100),
    primeiro_atendimento VARCHAR(10),
    alerta_retorno   TEXT,
    saldo_devedor    NUMERIC(10,2) NOT NULL DEFAULT 0,
    total_faturado   NUMERIC(10,2) NOT NULL DEFAULT 0,
    num_atendimentos INTEGER NOT NULL DEFAULT 0,
    CONSTRAINT ck_saldo_nao_negativo CHECK (saldo_devedor >= 0)
);

CREATE TABLE IF NOT EXISTS consultas (
    consulta_id  SERIAL PRIMARY KEY,
    paciente_id  INTEGER NOT NULL REFERENCES pacientes(paciente_id),
    func_id      INTEGER NOT NULL REFERENCES funcionarios(func_id),
    data_hora    TIMESTAMP NOT NULL,
    procedimento VARCHAR(50) NOT NULL,
    dentista     VARCHAR(100) NOT NULL,
    valor        NUMERIC(10,2) NOT NULL,
    status       VARCHAR(15) NOT NULL DEFAULT 'agendada',
    CONSTRAINT ck_valor_positivo CHECK (valor > 0),
    CONSTRAINT ck_status CHECK (status IN ('agendada','finalizada','cancelada'))
);

CREATE TABLE IF NOT EXISTS historico_procedimentos (
    hist_id     SERIAL PRIMARY KEY,
    paciente_id INTEGER NOT NULL REFERENCES pacientes(paciente_id),
    data        VARCHAR(10) NOT NULL,
    servico     VARCHAR(100) NOT NULL,
    dentista    VARCHAR(100) NOT NULL,
    valor       NUMERIC(10,2) NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS anexos (
    anexo_id    SERIAL PRIMARY KEY,
    paciente_id INTEGER NOT NULL REFERENCES pacientes(paciente_id),
    categoria   VARCHAR(20) NOT NULL,
    nome        VARCHAR(255) NOT NULL,
    kb          NUMERIC(10,1) NOT NULL DEFAULT 0,
    CONSTRAINT ck_categoria CHECK (categoria IN ('raio_x','documentos','contratuais'))
);

CREATE INDEX IF NOT EXISTS idx_pacientes_cpf ON pacientes(cpf);

-- Funcionarios (senha de todos: '1234')
INSERT INTO funcionarios (nome,email,senha_hash,papel) VALUES
('Dra. Helena Monteiro','helena@nobuyuki.com','03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4','dentista'),
('Dr. Miguel Andrade','miguel@nobuyuki.com','03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4','dentista'),
('Dra. Paula Ribeiro','paula@nobuyuki.com','03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4','dentista'),
('Dr. Ricardo Souza','ricardo@nobuyuki.com','03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4','dentista'),
('Recepção','recepcao@nobuyuki.com','03ac674216f3e15c761ee1a5e255f067953623c8b388b4459e13f978d7c846f4','secretaria')
ON CONFLICT (email) DO NOTHING;

-- Pacientes
INSERT INTO pacientes (nome,cpf,telefone,anamnese,ultima_consulta,procedimento,dentista,primeiro_atendimento,alerta_retorno,saldo_devedor,total_faturado,num_atendimentos) VALUES
('Ana Costa','12345678909','(11) 98765-4321','Sem alergias medicamentosas. Hipertensão controlada (losartana).','10/03/2026','Limpeza','Dra. Helena Monteiro','14/08/2024','Próxima profilaxia sugerida até 10/09/2026.',0,2840,8),
('Bruno Silva','23456789010','(21) 97654-3210','Alergia à penicilina. Diabete tipo 2 (uso de metformina).','09/03/2026','Restauração','Dr. Miguel Andrade','03/02/2025','Retorno para avaliação da restauração em 20-30 dias.',350,5120,11),
('Carla Mendes','34567890121','(31) 96543-2109','Nega alergias. Ansiedade leve; prefere explicação detalhada.','11/03/2026','Avaliação','Dra. Paula Ribeiro','22/11/2025','Agendar início de tratamento ortodôntico após orçamento.',120,980,4),
('Daniel Rocha','45678901232','(41) 95432-1098','Bruxismo relatado. Sem alergias conhecidas.','08/03/2026','Canal','Dr. Ricardo Souza','07/01/2026','Concluir tratamento de canal - próxima sessão em até 15 dias.',890,3200,5),
('Elena Prado','56789012343','(51) 94321-0987','Uso de anticoagulante - comunicar antes de procedimentos.','07/03/2026','Extração','Dra. Helena Monteiro','19/05/2025','Avaliar cicatrização em 7 dias.',0,1750,6),
('Felipe Amaral','67890123454','(61) 93210-9876','Sensibilidade dentária moderada. Sem comorbidades.','05/03/2026','Clareamento','Dra. Paula Ribeiro','30/09/2025','Sessão de revisão do clareamento em 30 dias.',200,2400,7),
('Gisele Nunes','78901234565','(71) 92109-8765','Alergia a látex (luvas sem látex). Hipotireoidismo.','12/03/2026','Prótese','Dr. Miguel Andrade','11/12/2025','Prova da prótese marcada - confirmar encaixe e cor.',1200,6800,9),
('Henrique Dias','89012345676','(81) 91098-7654','Tabagista (10 anos). Orientado sobre riscos periodontais.','06/03/2026','Limpeza','Dra. Helena Monteiro','18/04/2025','Retorno preventivo sugerido em 6 meses.',0,1320,5),
('Isabela Freitas','90123456787','(85) 90987-6543','Gestante (2o trimestre) - priorizar emergências.','04/03/2026','Avaliação','Dr. Ricardo Souza','04/03/2026','Reavaliação pós-parto para planejamento completo.',80,220,1),
('João Pedro Mota','01234567898','(92) 89876-5432','Criança 11 anos; asma leve (trazer bombinha).','02/03/2026','Restauração','Dra. Paula Ribeiro','15/06/2024','Manter higiene; retorno em 45 dias.',0,1980,10)
ON CONFLICT (cpf) DO NOTHING;

-- Historico de procedimentos
INSERT INTO historico_procedimentos (paciente_id,data,servico,dentista,valor) VALUES
(1,'10/03/2026','Limpeza','Dra. Helena Monteiro',280),
(1,'02/12/2025','Avaliação','Dr. Miguel Andrade',150),
(1,'18/08/2025','Restauração','Dra. Helena Monteiro',420),
(2,'09/03/2026','Restauração','Dr. Miguel Andrade',380),
(2,'15/01/2026','Canal','Dr. Ricardo Souza',1200),
(2,'03/11/2025','Limpeza','Dra. Helena Monteiro',260),
(3,'11/03/2026','Avaliação','Dra. Paula Ribeiro',180),
(3,'05/01/2026','Radiografia panorâmica','Dra. Paula Ribeiro',220),
(4,'08/03/2026','Canal (sessão 2)','Dr. Ricardo Souza',650),
(4,'28/02/2026','Canal (sessão 1)','Dr. Ricardo Souza',700),
(5,'07/03/2026','Extração','Dra. Helena Monteiro',320),
(5,'12/11/2025','Limpeza','Dra. Helena Monteiro',270),
(6,'05/03/2026','Clareamento (sessão)','Dra. Paula Ribeiro',450),
(6,'10/02/2026','Limpeza','Dra. Helena Monteiro',280),
(7,'12/03/2026','Prótese (moldagem)','Dr. Miguel Andrade',900),
(7,'20/02/2026','Preparo','Dr. Miguel Andrade',1100),
(7,'02/01/2026','Avaliação','Dr. Miguel Andrade',200),
(8,'06/03/2026','Limpeza','Dra. Helena Monteiro',290),
(8,'08/11/2025','Restauração','Dr. Miguel Andrade',360),
(9,'04/03/2026','Avaliação gestante','Dr. Ricardo Souza',220),
(10,'02/03/2026','Restauração','Dra. Paula Ribeiro',310),
(10,'19/12/2025','Aplicação de flúor','Dra. Paula Ribeiro',120),
(10,'03/10/2025','Limpeza','Dra. Helena Monteiro',250);

-- Consultas da semana corrente
INSERT INTO consultas (paciente_id,func_id,data_hora,procedimento,dentista,valor,status) VALUES
(1,1,'2026-06-01 08:00:00','Limpeza','Dra. Helena Monteiro',280,'agendada'),
(2,2,'2026-06-01 09:30:00','Restauração','Dr. Miguel Andrade',380,'agendada'),
(3,3,'2026-06-02 10:00:00','Avaliação','Dra. Paula Ribeiro',180,'finalizada'),
(4,4,'2026-06-02 14:30:00','Canal','Dr. Ricardo Souza',650,'agendada'),
(5,1,'2026-06-03 08:30:00','Extração','Dra. Helena Monteiro',320,'cancelada'),
(6,3,'2026-06-03 11:00:00','Clareamento','Dra. Paula Ribeiro',450,'agendada'),
(7,2,'2026-06-04 09:00:00','Prótese','Dr. Miguel Andrade',900,'agendada'),
(8,1,'2026-06-05 15:00:00','Limpeza','Dra. Helena Monteiro',290,'finalizada'),
(9,4,'2026-06-06 10:30:00','Avaliação','Dr. Ricardo Souza',220,'agendada'),
(10,3,'2026-06-06 14:00:00','Restauração','Dra. Paula Ribeiro',310,'agendada');
