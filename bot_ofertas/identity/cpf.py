import re


class InvalidCpfError(ValueError):
    pass


def normalize_cpf(cpf: str) -> str:
    value = cpf or ""
    if not re.fullmatch(r"[0-9.\-\s]+", value):
        raise InvalidCpfError("CPF inválido.")
    normalized = re.sub(r"[.\-\s]", "", value)
    if len(normalized) != 11 or len(set(normalized)) == 1:
        raise InvalidCpfError("CPF inválido.")
    if not _has_valid_digits(normalized):
        raise InvalidCpfError("CPF inválido.")
    return normalized


def format_cpf(cpf: str) -> str:
    normalized = normalize_cpf(cpf)
    return f"{normalized[:3]}.{normalized[3:6]}.{normalized[6:9]}.{normalized[9:]}"


def _has_valid_digits(cpf: str) -> bool:
    first_digit = _calculate_digit(cpf[:9])
    second_digit = _calculate_digit(cpf[:9] + str(first_digit))
    return cpf[9:] == f"{first_digit}{second_digit}"


def _calculate_digit(partial_cpf: str) -> int:
    weight_start = len(partial_cpf) + 1
    total = sum(int(value) * (weight_start - index) for index, value in enumerate(partial_cpf))
    remainder = total % 11
    return 0 if remainder < 2 else 11 - remainder
