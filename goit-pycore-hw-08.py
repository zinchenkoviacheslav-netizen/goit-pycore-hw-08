from collections import UserDict
from datetime import datetime, timedelta
import pickle


class Field:
    """Базовий клас для полів запису"""
    def __init__(self, value):
        self.value = value

    def __str__(self):
        return str(self.value)


class Birthday(Field):
    """Клас для зберігання дня народження з валідацією формату DD.MM.YYYY"""
    def __init__(self, value):
        try:
            # Перетворюємо рядок у datetime об'єкт
            birthday = datetime.strptime(value, "%d.%m.%Y")
        except ValueError:
            raise ValueError("Invalid date format. Use DD.MM.YYYY")
        super().__init__(birthday)


class Name(Field):
    """Клас для зберігання імені контакту. Обов'язкове поле"""
    def __init__(self, value):
        if not value:
            raise ValueError("Ім'я не може бути порожнім")
        super().__init__(value)


class Phone(Field):
    """Клас для зберігання номера телефону. Валідація: 10 цифр"""
    def __init__(self, value):
        if not (len(value) == 10 and value.isdigit()):
            raise ValueError("Неправильний формат телефону")
        super().__init__(value)


class Record:
    """Клас для зберігання інформації про контакт"""
    def __init__(self, name):
        self.name = Name(name)
        self.phones = []
        self.birthday = None

    def add_phone(self, phone):
        """Додає телефон до списку"""
        phone_obj = Phone(phone)
        self.phones.append(phone_obj)

    def add_birthday(self, birthday):
        """Додає день народження до контакту"""
        birthday_obj = Birthday(birthday)
        self.birthday = birthday_obj

    def remove_phone(self, phone):
        """Видаляє телефон зі списку"""
        for found_phone in self.phones:
            if found_phone.value == phone:
                self.phones.remove(found_phone)
                break

    def edit_phone(self, old_phone, new_phone):
        """Редагує телефон (видаляє старий, додає новий)"""
        self.remove_phone(old_phone)
        self.add_phone(new_phone)

    def find_phone(self, phone):
        """Знаходить телефон у списку. Повертає об'єкт Phone або None"""
        for found_phone_obj in self.phones:
            if found_phone_obj.value == phone:
                return found_phone_obj
        return None

    def __str__(self):
        """Повертає рядкове представлення контакту"""
        phones_str = '; '.join(p.value for p in self.phones)
        result = f"Contact name: {self.name.value}, phones: {phones_str}"
        if self.birthday:
            result += f", birthday: {self.birthday.value.strftime('%d.%m.%Y')}"
        return result


class AddressBook(UserDict):
    """Клас для зберігання та управління записами"""
    def add_record(self, record):
        """Додає запис до адресної книги"""
        self.data[record.name.value] = record

    def find(self, name):
        """Знаходить запис за ім'ям. Повертає Record або None"""
        return self.data.get(name)

    def delete(self, name):
        """Видаляє запис за ім'ям"""
        if name in self.data:
            del self.data[name]

    def get_upcoming_birthdays(self):
        """Повертає список користувачів, яких потрібно привітати на наступному тижні"""
        today = datetime.today().date()
        upcoming_birthdays = []

        for record in self.data.values():
            # Пропускаємо контакти без дня народження
            if not record.birthday:
                continue

            # Отримуємо дату народження
            birthday = record.birthday.value.date()
            # Переносимо день народження на поточний рік
            birthday_this_year = birthday.replace(year=today.year)

            # Якщо день народження вже минув цього року, беремо наступний рік
            if birthday_this_year < today:
                birthday_this_year = birthday_this_year.replace(year=today.year + 1)

            # Рахуємо кількість днів до дня народження
            delta_days = (birthday_this_year - today).days

            # Перевіряємо чи день народження протягом наступних 7 днів
            if 0 <= delta_days <= 7:
                weekday = birthday_this_year.weekday()

                # Якщо день народження випадає на суботу, переносимо на понеділок
                if weekday == 5:
                    congratulation_date = birthday_this_year + timedelta(days=2)
                # Якщо на неділю, також переносимо на понеділок
                elif weekday == 6:
                    congratulation_date = birthday_this_year + timedelta(days=1)
                else:
                    congratulation_date = birthday_this_year

                # Додаємо до списку
                upcoming_birthdays.append({
                    "name": record.name.value,
                    "congratulation_date": congratulation_date.strftime("%d.%m.%Y")
                })
        
        return upcoming_birthdays


# Функції для роботи з ботом

def parse_input(user_input):
    """Розбирає введення користувача на команду та аргументи"""
    cmd, *args = user_input.split()
    cmd = cmd.strip().lower()
    return cmd, *args


def input_error(func):
    """Декоратор для обробки помилок введення"""
    def inner(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except ValueError as e:
            return str(e)
        except KeyError:
            return "Contact not found."
        except IndexError:
            return "Not enough arguments."
    return inner


@input_error
def add_contact(args, book):
    """Додає новий контакт або оновлює існуючий"""
    name, phone, *_ = args
    record = book.find(name)
    message = "Contact updated."

    if record is None:
        record = Record(name)
        book.add_record(record)
        message = "Contact added."

    if phone:
        record.add_phone(phone)

    return message


@input_error
def change_contact(args, book):
    """Змінює телефон існуючого контакту"""
    name, old_phone, new_phone = args
    record = book.find(name)

    if record is None:
        return "Contact not found."

    record.edit_phone(old_phone, new_phone)
    return "Contact updated."


@input_error
def show_phone(args, book):
    """Показує телефони вказаного контакту"""
    name, *_ = args
    record = book.find(name)

    if record is None:
        return "Contact not found."

    phones = "; ".join(phone.value for phone in record.phones)
    return f"{name}: {phones}"


@input_error
def show_all(_, book):
    """Показує всі контакти в адресній книзі"""
    if not book.data:
        return "No contacts found."

    result = []
    for record in book.data.values():
        result.append(str(record))

    return "\n".join(result)


@input_error
def add_birthday(args, book):
    """Додає день народження до контакту"""
    name, birthday = args
    record = book.find(name)

    if record is None:
        return "Contact not found."

    record.add_birthday(birthday)
    return "Birthday added."


@input_error
def show_birthday(args, book):
    """Показує день народження вказаного контакту"""
    name, *_ = args
    record = book.find(name)

    if record is None:
        return "Contact not found."

    if not record.birthday:
        return "Birthday not found."

    return record.birthday.value.strftime("%d.%m.%Y")


@input_error
def birthdays(_, book):
    """Показує дні народження на наступному тижні"""
    upcoming = book.get_upcoming_birthdays()

    if not upcoming:
        return "No upcoming birthdays."

    result = []
    for user in upcoming:
        name = user["name"]
        date = user["congratulation_date"]
        line = f"{name}: {date}"
        result.append(line)

    return "\n".join(result)


def save_data(book, filename="addressbook.pkl"):
    """Зберігає адресну книгу у файл"""
    with open(filename, "wb") as f:
        pickle.dump(book, f)


def load_data(filename="addressbook.pkl"):
    """Завантажує адресну книгу з файлу"""
    try:
        with open(filename, "rb") as f:
            return pickle.load(f)
    except FileNotFoundError:
        return AddressBook()  # Повертаємо нову книгу, якщо файл не знайдено


def main():
    """Головна функція програми - запускає бота-асистента"""
    book = load_data()
    print("Welcome to the assistant bot!")

    while True:
        user_input = input("Enter a command: ")
        command, *args = parse_input(user_input)

        if command in ["close", "exit"]:
            print("Good bye!")
            save_data(book)
            break

        elif command == "hello":
            print("How can I help you?")

        elif command == "add":
            print(add_contact(args, book))

        elif command == "change":
            print(change_contact(args, book))

        elif command == "phone":
            print(show_phone(args, book))

        elif command == "all":
            print(show_all(args, book))

        elif command == "add-birthday":
            print(add_birthday(args, book))

        elif command == "show-birthday":
            print(show_birthday(args, book))

        elif command == "birthdays":
            print(birthdays(args, book))

        else:
            print("Invalid command.")


if __name__ == "__main__":
    main()