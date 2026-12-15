"""Address identity and per-address history namespaces."""
from hashlib import sha256


def address_id(data):
    return f"{data['city_sym']}:{data.get('street_sym') or 'ALL'}"


def reconfigured_data(old, new):
    original = old.get('history_original_address', address_id(old))
    visited = set(old.get('history_addresses', [])) | {address_id(old), address_id(new)}
    return {**old, **new, 'history_original_address': original,
            'history_addresses': sorted(visited)}


def history_key(domain, entry_id, data, address=None):
    address = address or address_id(data)
    original = data.get('history_original_address', address_id(data))
    base = f'{domain}.history.{entry_id}'
    return base if address == original else f'{base}.{sha256(address.encode()).hexdigest()}'


def history_keys(domain, entry_id, data):
    addresses = set(data.get('history_addresses', [])) | {address_id(data), data.get('history_original_address', address_id(data))}
    return {history_key(domain, entry_id, data, a) for a in addresses}
