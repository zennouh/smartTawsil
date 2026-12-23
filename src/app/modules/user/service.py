from sqlalchemy.exc import IntegrityError

from app.core import ConflictException, NotFoundException
from app.core.security import create_access_token, hash_password, verify_password
from app.modules.client.model import ClientExp
from app.modules.delivery.model import Livreur
from app.modules.recipient.model import Destinataire

from .enum import SignupType, UserRole
from .exceptions import EmailAlreadyExistsException, InvalidCredentialsException
from .model import User
from .repository import UserRepository
from .schemas import SignupRequest, TokenResponse

_SIGNUP_ROLES: dict[SignupType, UserRole] = {
    SignupType.CLIENT: UserRole.CLIENT,
    SignupType.RECIPIENT: UserRole.RECIPIENT,
    SignupType.DELIVERY: UserRole.DELIVERY_PERSON,
}


class UserService:
    def __init__(self, repo: UserRepository) -> None:
        self.repo = repo

    def login(self, email: str, password: str) -> TokenResponse:
        user = self.repo.get_by_email(email)
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsException()

        return TokenResponse(access_token=create_access_token(user.id, user.role))

    def signup(self, signup_data: SignupRequest) -> TokenResponse:
        email = str(signup_data.email).strip().lower()
        if self.repo.get_by_email(email) is not None:
            raise EmailAlreadyExistsException()

        if signup_data.type is SignupType.DELIVERY and not self.repo.zone_exists(
            signup_data.zone_id
        ):
            raise NotFoundException(
                f"There is no zone with this id: {signup_data.zone_id}"
            )

        user = User(
            email=email,
            password_hash=hash_password(signup_data.password),
            role=_SIGNUP_ROLES[signup_data.type],
        )
        profile = self._build_profile(user, signup_data, email)

        try:
            # Keep user and profile creation atomic so a token is never issued
            # for a partial account.
            self.repo.add_with_profile(user, profile)
        except IntegrityError as exc:
            self.repo.rollback()
            raise ConflictException("Could not create account due to a conflict.") from exc

        return TokenResponse(access_token=create_access_token(user.id, user.role))

    def create_manager(self, email: str, password: str) -> User:
        normalized = email.strip().lower()
        if self.repo.get_by_email(normalized) is not None:
            raise EmailAlreadyExistsException()

        user = User(
            email=normalized,
            password_hash=hash_password(password),
            role=UserRole.MANAGER,
        )

        try:
            return self.repo.add(user)
        except IntegrityError:
            self.repo.rollback()
            raise EmailAlreadyExistsException()

    @staticmethod
    def _build_profile(user: User, signup_data: SignupRequest, email: str):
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
