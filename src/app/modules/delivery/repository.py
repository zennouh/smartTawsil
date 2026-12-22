
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from .model import Livreur
from .schemas import LivreurCreate, LivreurUpdate

class LivreurRepo:
    
    db: Session
    
    def __init__(self, db: Session):
        self.db = db
        
    def create_livreur(self, livreur_data: LivreurCreate) -> Livreur:
        livreur = Livreur(**livreur_data.model_dump())
        self.db.add(livreur)
        self.db.commit()
        self.db.refresh(livreur)
        return livreur


    def get_all_livreurs(self) -> list[Livreur]:
        stmt = select(Livreur).options(
            selectinload(Livreur.zone),
        )
        result = self.db.scalars(stmt).all()
        return list(result)



    def get_livreur_by_id(self, livreur_id: UUID) -> Livreur | None:
        return self.db.get(Livreur, livreur_id)

    def get_livreur_by_user_id(self, user_id: UUID) -> Livreur | None:
        stmt = select(Livreur).where(Livreur.user_id == user_id)
        return self.db.scalar(stmt)


    def update_livreur(
        self,
        livreur: Livreur,
        livreur_update: LivreurUpdate
    ) -> Livreur:

        update_data = livreur_update.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(livreur, key, value)
        self.db.commit()
        self.db.refresh(livreur)
        return livreur


    def delete_livreur(self, livreur: Livreur) -> None:
        self.db.delete(livreur)
        self.db.commit()
