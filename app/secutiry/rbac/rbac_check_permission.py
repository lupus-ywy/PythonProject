from app.model.auth_model import UserInDB
from app.secutiry.rbac.perm import check_permission


class KBPermission:
    KB_MANAGE_DOCS = 'kb.manage_docs'
class LeavePermission:
    LEAVE_APPROVE = 'leave.approve'
def require_kb_manage_docs(user: UserInDB) -> None:
    check_permission(user, KBPermission.KB_MANAGE_DOCS)