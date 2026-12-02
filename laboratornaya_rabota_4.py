from typing import Any, Callable, Generic, Protocol, TypeVar


# ============================================================
# 1. Протокол обработчика событий
# ============================================================

TEventArgs = TypeVar("TEventArgs")


class EventArgs:
    """Базовый класс (маркер) для аргументов событий."""
    pass


class EventHandler(Protocol, Generic[TEventArgs]):
    """Любой объект с методом handle(sender, args) может быть обработчиком."""

    def handle(self, sender: Any, args: TEventArgs) -> None:
        ...


# ============================================================
# 2. Класс Event: подписка, отписка и вызов обработчиков
# ============================================================

class Event(Generic[TEventArgs]):
    def __init__(self) -> None:
        self._handlers: list[EventHandler[TEventArgs]] = []

    def __iadd__(self, handler: EventHandler[TEventArgs]):
        if handler not in self._handlers:
            self._handlers.append(handler)
        return self

    def __isub__(self, handler: EventHandler[TEventArgs]):
        if handler in self._handlers:
            self._handlers.remove(handler)
        return self

    def invoke(self, sender: Any, args: TEventArgs) -> None:
        # Используем копию списка, чтобы изменение подписок
        # во время оповещения не нарушало текущий проход.
        for handler in self._handlers.copy():
            handler.handle(sender, args)

    def __call__(self, sender: Any, args: TEventArgs) -> None:
        self.invoke(sender, args)


# ============================================================
# 3. Аргументы событий изменения свойств
# ============================================================

class PropertyChangedEventArgs(EventArgs):
    def __init__(self, property_name: str) -> None:
        self.property_name = property_name


class PropertyChangingEventArgs(EventArgs):
    def __init__(
        self,
        property_name: str,
        old_value: Any,
        new_value: Any
    ) -> None:
        self.property_name = property_name
        self.old_value = old_value
        self.new_value = new_value
        self.can_change = True


# ============================================================
# 4. Обработчик события PropertyChanged
# ============================================================

class PropertyChangedHandler:
    def handle(
        self,
        sender: Any,
        args: PropertyChangedEventArgs
    ) -> None:
        print(
            f"[ИЗМЕНЕНО] Объект {sender.__class__.__name__}: "
            f"свойство '{args.property_name}' успешно изменено."
        )


# ============================================================
# 5. Обработчик события PropertyChanging (валидатор)
# ============================================================

class PropertyChangingValidator:
    def __init__(
        self,
        rules: dict[str, Callable[[Any], bool]]
    ) -> None:
        self.rules = rules

    def handle(
        self,
        sender: Any,
        args: PropertyChangingEventArgs
    ) -> None:
        print(
            f"[ПРОВЕРКА] {sender.__class__.__name__}, "
            f"свойство '{args.property_name}': "
            f"{args.old_value!r} -> {args.new_value!r}"
        )

        rule = self.rules.get(args.property_name)

        if rule is not None and not rule(args.new_value):
            args.can_change = False
            print("[ОТКАЗ] Новое значение не прошло валидацию.")
        else:
            print("[РАЗРЕШЕНО] Проверка пройдена.")


# ============================================================
# 6. Базовый класс объектов с отслеживанием изменений
# ============================================================

class ObservableObject:
    def __init__(self) -> None:
        self.property_changed: Event[PropertyChangedEventArgs] = Event()
        self.property_changing: Event[PropertyChangingEventArgs] = Event()

    def _set_property(self, field_name: str, value: Any) -> None:
        old_value = getattr(self, field_name)

        if old_value == value:
            print(f"[ИНФО] Значение '{field_name}' не изменилось.")
            return

        # Событие ДО изменения значения.
        changing_args = PropertyChangingEventArgs(
            field_name, old_value, value
        )
        self.property_changing.invoke(self, changing_args)

        # Если хотя бы один валидатор запретил изменение,
        # значение остаётся прежним.
        if not changing_args.can_change:
            print(
                f"[ОТМЕНА] Свойство '{field_name}' "
                f"сохранило прежнее значение: {old_value!r}.\n"
            )
            return

        setattr(self, field_name, value)

        # Событие ПОСЛЕ успешного изменения.
        changed_args = PropertyChangedEventArgs(field_name)
        self.property_changed.invoke(self, changed_args)
        print()


# ============================================================
# 7. Класс User: три свойства
# ============================================================

class User(ObservableObject):
    def __init__(self, name: str, age: int, email: str) -> None:
        super().__init__()
        self._name = name
        self._age = age
        self._email = email

    @property
    def name(self) -> str:
        return self._name

    @name.setter
    def name(self, value: str) -> None:
        self._set_property("_name", value)

    @property
    def age(self) -> int:
        return self._age

    @age.setter
    def age(self, value: int) -> None:
        self._set_property("_age", value)

    @property
    def email(self) -> str:
        return self._email

    @email.setter
    def email(self, value: str) -> None:
        self._set_property("_email", value)


# ============================================================
# 8. Класс Product: три свойства
# ============================================================

class Product(ObservableObject):
    def __init__(self, title: str, price: float, quantity: int) -> None:
        super().__init__()
        self._title = title
        self._price = price
        self._quantity = quantity

    @property
    def title(self) -> str:
        return self._title

    @title.setter
    def title(self, value: str) -> None:
        self._set_property("_title", value)

    @property
    def price(self) -> float:
        return self._price

    @price.setter
    def price(self, value: float) -> None:
        self._set_property("_price", value)

    @property
    def quantity(self) -> int:
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        self._set_property("_quantity", value)


# ============================================================
# 9. Демонстрация работы программы
# ============================================================

def main() -> None:
    print("=" * 60)
    print("ЛАБОРАТОРНАЯ РАБОТА № 4")
    print("Валидация и автообновление через события (Observer)")
    print("=" * 60)

    # Создаём обработчики.
    changed_handler = PropertyChangedHandler()

    user_validator = PropertyChangingValidator({
        "name": lambda value: isinstance(value, str) and len(value) > 0,
        "age": lambda value: isinstance(value, int)
                            and not isinstance(value, bool)
                            and 0 <= value <= 120,
        "email": lambda value: isinstance(value, str)
                               and "@" in value and "." in value,
    })

    product_validator = PropertyChangingValidator({
        "title": lambda value: isinstance(value, str) and len(value) > 0,
        "price": lambda value: isinstance(value, (int, float))
                               and not isinstance(value, bool)
                               and value > 0,
        "quantity": lambda value: isinstance(value, int)
                                  and not isinstance(value, bool)
                                  and value >= 0,
    })

    # Создаём объекты.
    user = User("Павел", 19, "pavel@example.com")
    product = Product("Ноутбук", 75000.0, 5)

    # Подписываем обработчики на события объектов.
    user.property_changed += changed_handler
    user.property_changing += user_validator

    product.property_changed += changed_handler
    product.property_changing += product_validator

    print("\n--- 1. УСПЕШНОЕ ИЗМЕНЕНИЕ СВОЙСТВ ---")
    user.age = 20
    product.price = 70000.0

    print("--- 2. НЕУДАЧНОЕ ИЗМЕНЕНИЕ (ВАЛИДАЦИЯ НЕ ПРОЙДЕНА) ---")
    user.age = 150
    product.price = -100.0

    print("--- 3. ОТСУТСТВИЕ ИЗМЕНЕНИЯ ПРИ ОТКЛОНЕНИИ ---")
    print(f"Возраст пользователя: {user.age}")
    print(f"Цена товара: {product.price:.2f}\n")

    print("--- 4. ОТПИСКА ОТ ОБРАБОТЧИКА ---")
    user.property_changed -= changed_handler
    print("Обработчик PropertyChangedHandler отписан от события User.")

    print("\n--- 5. ПОВТОРНОЕ ИЗМЕНЕНИЕ ПОСЛЕ ОТПИСКИ ---")
    user.name = "Александр"
    print(
        "Свойство изменилось, но уведомление об изменении "
        "от отписанного обработчика больше не поступает."
    )

    print("\n--- 6. ПРОВЕРКА ДРУГИХ СВОЙСТВ ---")
    product.quantity = 10
    user.email = "new_email@example.com"

    print("\n--- ИТОГОВОЕ СОСТОЯНИЕ ОБЪЕКТОВ ---")
    print(
        f"User: name={user.name}, age={user.age}, email={user.email}"
    )
    print(
        f"Product: title={product.title}, "
        f"price={product.price}, quantity={product.quantity}"
    )


if __name__ == "__main__":
    main()
