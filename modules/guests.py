class Guest:
    def __init__(self, guest_id, name, phone, email=""):
        if guest_id.strip() == "":
            raise ValueError("ID number cannot be empty")
        if name.strip() == "":
            raise ValueError("name cannot be empty")
        for char in name:
            if char.isdigit():
                raise ValueError("name cannot contain digits")
        self.guest_id = guest_id.strip()
        self.name = name.strip()
        self.update_contact(phone, email)

    def update_contact(self, phone=None, email=None):
        if phone is not None:
            cleaned = phone.replace("+", "").replace(" ", "")
            if not cleaned.isdigit():
                raise ValueError("digits only")
            if len(cleaned)<8 or len(cleaned)>15:
                raise ValueError("phone number must have between 8 and 15 digits")
            self.phone = phone.strip()
        if email is not None:
            self.email = email.strip()