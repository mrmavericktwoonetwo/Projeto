from sqlalchemy.orm import Session
from app.database import SessionLocal, engine, Base
from app.models import Paciente
from faker import Faker
import random

fake = Faker('pt_BR')

def seed_db():
    # Cria as tabelas se não existirem
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    try:
        print("Limpando dados antigos...")
        # Opcional: deleta tudo para não duplicar CPFs ao rodar de novo
        db.query(Paciente).delete()
        
        print("Gerando 50 pacientes fictícios...")
        for _ in range(50):
            novo_paciente = Paciente(
                nome=fake.name(),
                cpf=fake.cpf(),
                telefone=fake.cellphone_number(),
                data_nascimento=fake.date_of_birth(minimum_age=18, maximum_age=90),
                alergias=random.choice(["Nenhuma", "Penicilina", "Látex", "Iodo", "Dipirona"])
            )
            db.add(novo_paciente)
        
        db.commit()
        print("Sucesso! 50 pacientes inseridos no SQL Server.")
    except Exception as e:
        print(f"Erro ao popular banco: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_db()