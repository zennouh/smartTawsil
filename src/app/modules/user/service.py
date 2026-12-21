from sqlalchemy.exc import IntegrityError

from app.core.security import create_access_token, hash_password, verify_password

from app.modules.client.model import ClientExp
from app.modules.delivery.model import Livreur
from app.modules.recipient.model import Destinataire

from .enum import SignupType, UserRole
from .exceptions import EmailAlreadyExistsException, InvalidCredentialsException
from .model import User
from .repository import UserRepository
from .schemas import SignupRequest, TokenResponse


class UserService:

    def __init__(self, repo: UserRepository):
        self.repo = repo

    def login(self, email: str, password: str) -> TokenResponse:
        user = self.repo.get_by_email(email)

        if user is None:
            raise InvalidCredentialsException()

        if not verify_password(password, user.password_hash):
            raise InvalidCredentialsException()

        return TokenResponse(
            access_token=create_access_token(user.id, user.role),
        )

    def signup(self, signup_data: SignupRequest) -> TokenResponse:
        email = str(signup_data.email).strip().lower()
        if self.repo.get_by_email(email) is not None:
            raise EmailAlreadyExistsException()

        role = self._role_for(signup_data.type)
        user = User(
            email=email,
            password_hash=hash_password(signup_data.password),
            role=role,
        )
        profile = self._profile_for(user, signup_data, email)

        try:
            # A user and its role-specific profile must either both exist or
            # neither exist.  This also ensures the token is issued only after
            # the transaction has completed successfully.
            self.repo.db.add_all([user, profile])
            self.repo.db.commit()
            self.repo.db.refresh(user)
        except IntegrityError:
            self.repo.db.rollback()
            raise EmailAlreadyExistsException()

        return TokenResponse(access_token=create_access_token(user.id, user.role))

    @staticmethod
    def _role_for(signup_type: SignupType) -> UserRole:
        return {
            SignupType.CLIENT: UserRole.CLIENT,
            SignupType.RECIPIENT: UserRole.RECIPIENT,
            SignupType.DELIVERY: UserRole.DELIVERY_PERSON,
        }[signup_type]

    @staticmethod
    def _profile_for(user: User, signup_data: SignupRequest, email: str):
        common = {
            "name": signup_data.name,
            "last_name": signup_data.last_name,
            "telephone": signup_data.telephone,
            "user": user,
        }
        if signup_data.type is SignupType.CLIENT:
            return ClientExp(**common, email=email, adress=signup_data.adress)
        if signup_data.type is SignupType.RECIPIENT:
            return Destinataire(**common, email=email, adress=signup_data.adress)
        return Livreur(
            **common,
            vehicule=signup_data.vehicule,
            zone_id=signup_data.zone_id,
        )

    def create_manager(self, email: str, password: str) -> User:
        email = email.strip().lower()

        if self.repo.get_by_email(email) is not None:
            raise EmailAlreadyExistsException()

        user = User(
            email=email,
            password_hash=hash_password(password),
            role=UserRole.MANAGER,
        )

        try:
            return self.repo.add(user)
        except IntegrityError:
            self.repo.db.rollback()
            raise EmailAlreadyExistsException()
