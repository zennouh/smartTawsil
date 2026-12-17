


from app.modules.zone.schemas import ZoneUpdate

from .repository import LivreurRepo
from app.core import NotFoundException
from .schemas import LivreurCreate, LivreurUpdate, LivreurResponse

class LivreurService:
    
    repo: LivreurRepo
    def __init__(self, repo: LivreurRepo):
        self.repo = repo
    
    def create_livreur(self, livreur_data: LivreurCreate)-> LivreurResponse:
        livreur = self.repo.create_livreur(livreur_data)
        livreur_response = LivreurResponse.model_validate(livreur)
        return livreur_response



    def get_all_livreurs(self)-> list[LivreurResponse]:
        livreurs = self.repo.get_all_livreurs()
        livreur_responses = [LivreurResponse.model_validate(livreur) for livreur in livreurs]
        return livreur_responses


    def get_livreur_by_id(self, livreur_id: int)-> LivreurResponse:
        livreur = self.repo.get_livreur_by_id(livreur_id)

        if livreur is None:
            raise NotFoundException(
                f"There is no livreur with this id: {livreur_id}"
            )

        return LivreurResponse.model_validate(livreur)


    def update_livreur(
        self,
        livreur_id: int,
        livreur_update: LivreurUpdate
    )-> LivreurResponse:
        with self.repo.db.begin():
            livreur = self.repo.get_livreur_by_id(livreur_id)

            if livreur is None:
                raise NotFoundException(
                    f"There is no livreur with this id: {livreur_id}"
                )

            return LivreurResponse.model_validate(self.repo.update_livreur(livreur, livreur_update))



    def delete_livreur(self, livreur_id: int) -> None:
            livreur = self.repo.get_livreur_by_id(livreur_id)

            if livreur is None:
                raise NotFoundException(
                    f"There is no livreur with this id: {livreur_id}"
                )

            self.repo.delete_livreur(livreur)