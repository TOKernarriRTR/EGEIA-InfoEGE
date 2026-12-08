import os
import unicodedata


# Запрещённые символы в именах файлов и папок Windows.
INVALID_FILENAME_CHARS = '<>:"/\\|?*'

# Ограничения Windows.
MAX_COMPONENT_LENGTH = 255
MAX_PATH_LENGTH = 259  # MAX_PATH без завершающего нулевого символа.

# Защита от случайного запуска слишком больших операций.
CONFIRM_COUNT = 1_000
MAX_COUNT = 100_000
MAX_TOTAL_OPERATIONS = 1_000_000
PROGRESS_INTERVAL_MIN = 50
MAX_DETAIL_MESSAGES = 10

# Зарезервированные системные имена Windows.
RESERVED_NAMES = (
    {"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
    | {f"COM{i}" for i in range(1, 10)}
    | {f"LPT{i}" for i in range(1, 10)}
    | {f"COM{i}" for i in ("¹", "²", "³")}
    | {f"LPT{i}" for i in ("¹", "²", "³")}
)


def is_valid_filename(name):
    """Проверяет допустимость имени файла или папки без расширения."""
    if not name or name in (".", ".."):
        return False

    if len(name) > MAX_COMPONENT_LENGTH:
        return False

    if any(
        ord(char) < 32 or char in INVALID_FILENAME_CHARS
        for char in name
    ):
        return False

    if name.endswith((".", " ")):
        return False

    # Windows считает зарезервированным и имя вида CON.txt.
    device_name = name.split(".", 1)[0].rstrip(" .").upper()
    return device_name not in RESERVED_NAMES


def is_valid_extension(extension):
    """Проверяет расширение файла. Точку в начале допускает."""
    if not extension or extension == ".":
        return False

    if len(extension) > MAX_COMPONENT_LENGTH:
        return False

    if extension.endswith((".", " ")) or any(
        char.isspace() for char in extension
    ):
        return False

    return not any(
        ord(char) < 32 or char in INVALID_FILENAME_CHARS
        for char in extension
    )


def normalize_name(name):
    """Нормализация имени для проверки повторов."""
    return unicodedata.normalize("NFC", name).casefold()


def has_duplicate_names(names):
    """Проверяет повторяющиеся имена без учёта регистра."""
    normalized = [normalize_name(name) for name in names]
    return len(normalized) != len(set(normalized))


def ask_yes_no(prompt):
    """Запрашивает однозначное подтверждение на русском или английском."""
    while True:
        answer = input(f"{prompt} (д/н): ").strip().casefold()
        if answer in {"д", "да", "y", "yes"}:
            return True
        if answer in {"н", "нет", "n", "no"}:
            return False
        print("Введите «д» или «н».")


def read_integer(prompt):
    """Запрашивает целое число."""
    while True:
        try:
            return int(input(prompt))
        except ValueError:
            print("Введите целое число!")


def read_positive_integer(prompt):
    """Запрашивает положительное число с подтверждением больших значений."""
    while True:
        number = read_integer(prompt)

        if number <= 0:
            print("Количество должно быть больше нуля!")
            continue

        if number > MAX_COUNT:
            print(f"Слишком большое значение. Максимум: {MAX_COUNT}.")
            continue

        if number > CONFIRM_COUNT and not ask_yes_no(
            f"Вы указали {number}. Продолжить с таким количеством?"
        ):
            continue

        return number


def collect_names(count, item_label_singular, item_label_plural):
    """Получает имена объектов вручную или формирует их нумерацией."""
    print("\nВыберите способ именования:")
    print("1. Ввести разные названия для каждого объекта")
    print("2. Использовать автоматическую нумерацию")

    mode = input("\nВаш выбор: ").strip()

    if mode == "1":
        names = []
        used_names = set()
        print(f"\nВведите названия {item_label_plural}:")

        for index in range(count):
            while True:
                item_name = input(
                    f"Название {item_label_singular} {index + 1}: "
                ).strip()

                if not is_valid_filename(item_name):
                    print(
                        "Некорректное название или превышена длина "
                        f"{MAX_COMPONENT_LENGTH} символов. Повторите ввод."
                    )
                    continue

                normalized = normalize_name(item_name)
                if normalized in used_names:
                    print(
                        "Такое название уже введено! "
                        "Введите другое."
                    )
                    continue

                names.append(item_name)
                used_names.add(normalized)
                break

    elif mode == "2":
        prefix = input(
            f"\nВведите общее начало названия {item_label_plural} "
            "(можно оставить пустым): "
        ).strip()

        if prefix and not is_valid_filename(prefix):
            print("Некорректное начало названия!")
            return None

        start = read_integer("\nС какого числа начать нумерацию? ")

        print("\nВыберите направление:")
        print("1. По возрастанию")
        print("2. По убыванию")
        direction = input("Ваш выбор: ").strip()

        if direction == "1":
            step = 1
        elif direction == "2":
            step = -1
        else:
            print("Неверный выбор!")
            return None

        numbers = [start + index * step for index in range(count)]

        if any(number < 0 for number in numbers):
            print("\nВНИМАНИЕ: последовательность содержит отрицательные числа.")
            if not ask_yes_no("Продолжить создание с отрицательными номерами?"):
                print("Создание отменено.")
                return None

        names = [f"{prefix}{number}" for number in numbers]

        for item_name in names:
            if not is_valid_filename(item_name):
                print(
                    "Автоматическая нумерация создала недопустимое "
                    f"имя или имя длиннее {MAX_COMPONENT_LENGTH} символов: "
                    f"{item_name}"
                )
                return None

    else:
        print("Неверный выбор!")
        return None

    if has_duplicate_names(names):
        print("Обнаружены повторяющиеся названия!")
        return None

    return names


def choose_base_folder():
    """Запрашивает папку, внутри которой будут создаваться объекты."""
    folder = input(
        "\nВведите папку для сохранения "
        "(Enter — текущая папка): "
    ).strip()

    if not folder:
        return os.getcwd()

    return os.path.abspath(os.path.expanduser(folder))


def is_path_too_long(path):
    """Проверяет полный путь по консервативному ограничению MAX_PATH Windows."""
    return len(os.path.abspath(path)) > MAX_PATH_LENGTH


def validate_target_paths(paths, description):
    """Проверяет длину полного пути до начала создания объектов."""
    for path in paths:
        if is_path_too_long(path):
            print(
                f"Слишком длинный путь для {description}: {path}\n"
                f"Длина полного пути не должна превышать "
                f"{MAX_PATH_LENGTH} символов."
            )
            return False
    return True


def get_progress_interval(total):
    """Ограничивает вывод прогресса примерно двадцатью строками."""
    return max(PROGRESS_INTERVAL_MIN, (total + 19) // 20)


def print_progress(processed, total, created, skipped, errors):
    """Выводит сводку прогресса, а не отдельную строку для каждого объекта."""
    print(
        f"[ПРОГРЕСС] {processed}/{total}; создано: {created}; "
        f"пропущено: {skipped}; ошибок: {errors}"
    )


def create_files_in_folders(file_names, extension, target_folders):
    """Создаёт один и тот же набор файлов в каждой выбранной папке.

    Список имён формируется один раз, поэтому состав и нумерация файлов
    совпадают во всех папках назначения.
    """
    created = 0
    skipped = 0
    errors = 0
    skipped_details = 0
    error_details = 0
    total = len(file_names) * len(target_folders)
    processed = 0
    progress_interval = get_progress_interval(total)

    for folder in target_folders:
        for file_name in file_names:
            full_name = file_name + extension
            file_path = os.path.join(folder, full_name)

            try:
                # Режим x запрещает перезапись файлов.
                with open(file_path, "x", encoding="utf-8"):
                    pass
                created += 1

            except FileExistsError:
                if skipped_details < MAX_DETAIL_MESSAGES:
                    if os.path.isdir(file_path):
                        print(
                            f"[ПРОПУСК] Одноимённая папка уже существует: "
                            f"{full_name}"
                        )
                    elif os.path.isfile(file_path):
                        print(f"[ПРОПУСК] Файл уже существует: {full_name}")
                    else:
                        print(f"[ПРОПУСК] Объект уже существует: {full_name}")
                    skipped_details += 1
                skipped += 1

            except (OSError, ValueError) as error:
                if error_details < MAX_DETAIL_MESSAGES:
                    print(f"[ОШИБКА] {full_name}: {error}")
                    error_details += 1
                errors += 1

            processed += 1
            if processed % progress_interval == 0 or processed == total:
                print_progress(processed, total, created, skipped, errors)

    if skipped > skipped_details:
        print(f"Дополнительных пропусков без подробного вывода: {skipped - skipped_details}")
    if errors > error_details:
        print(f"Дополнительных ошибок без подробного вывода: {errors - error_details}")

    return created, skipped, errors


def create_empty_folders(folder_names, base_folder):
    """Создаёт пустые папки непосредственно в выбранной директории."""
    created = 0
    skipped = 0
    errors = 0
    skipped_details = 0
    error_details = 0
    total = len(folder_names)
    progress_interval = get_progress_interval(total)

    for processed, folder_name in enumerate(folder_names, start=1):
        folder_path = os.path.join(base_folder, folder_name)

        try:
            os.mkdir(folder_path)
            created += 1

        except FileExistsError:
            if skipped_details < MAX_DETAIL_MESSAGES:
                if os.path.isdir(folder_path):
                    print(f"[ПРОПУСК] Папка уже существует: {folder_name}")
                else:
                    print(f"[ПРОПУСК] Одноимённый файл уже существует: {folder_name}")
                skipped_details += 1
            skipped += 1

        except (OSError, ValueError) as error:
            if error_details < MAX_DETAIL_MESSAGES:
                print(f"[ОШИБКА ПАПКИ] {folder_name}: {error}")
                error_details += 1
            errors += 1

        if processed % progress_interval == 0 or processed == total:
            print_progress(processed, total, created, skipped, errors)

    if skipped > skipped_details:
        print(f"Дополнительных пропусков без подробного вывода: {skipped - skipped_details}")
    if errors > error_details:
        print(f"Дополнительных ошибок без подробного вывода: {errors - error_details}")

    return created, skipped, errors


def confirm_total_operations(total):
    """Подтверждает или отклоняет слишком большой общий объём создания."""
    if total > MAX_TOTAL_OPERATIONS:
        print(
            "Объём операции слишком велик: "
            f"{total}. Максимум: {MAX_TOTAL_OPERATIONS}."
        )
        return False

    if total > CONFIRM_COUNT:
        return ask_yes_no(
            f"Всего запланировано операций: {total}. Продолжить?"
        )

    return True


def create_subfolders_in_each_parent(parent_paths, subfolder_names):
    """Создаёт одинаковый набор подпапок внутри каждой родительской папки."""
    created = 0
    skipped = 0
    errors = 0
    skipped_details = 0
    error_details = 0
    total = len(parent_paths) * len(subfolder_names)
    processed = 0
    progress_interval = get_progress_interval(total)

    for parent_path in parent_paths:
        for subfolder_name in subfolder_names:
            folder_path = os.path.join(parent_path, subfolder_name)

            try:
                os.mkdir(folder_path)
                created += 1

            except FileExistsError:
                if skipped_details < MAX_DETAIL_MESSAGES:
                    if os.path.isdir(folder_path):
                        print(
                            "[ПРОПУСК] Подпапка уже существует: "
                            f"{folder_path}"
                        )
                    else:
                        print(
                            "[ПРОПУСК] Одноимённый файл уже существует: "
                            f"{folder_path}"
                        )
                    skipped_details += 1
                skipped += 1

            except (OSError, ValueError) as error:
                if error_details < MAX_DETAIL_MESSAGES:
                    print(
                        f"[ОШИБКА ПОДПАПКИ] {folder_path}: {error}"
                    )
                    error_details += 1
                errors += 1

            processed += 1
            if processed % progress_interval == 0 or processed == total:
                print_progress(processed, total, created, skipped, errors)

    if skipped > skipped_details:
        print(
            "Дополнительных пропусков без подробного вывода: "
            f"{skipped - skipped_details}"
        )
    if errors > error_details:
        print(
            "Дополнительных ошибок без подробного вывода: "
            f"{errors - error_details}"
        )

    return created, skipped, errors


def create_files_or_folders():
    print("=" * 50)
    print("       ПРОГРАММА СОЗДАНИЯ ФАЙЛОВ И ПАПОК")
    print("=" * 50)

    print("\nЧто необходимо создать?")
    print("1. Файлы")
    print("2. Пустые папки")
    object_type = input("\nВаш выбор: ").strip()

    if object_type not in ("1", "2"):
        print("Неверный выбор!")
        return

    count_prompt = (
        "\nСколько файлов создать? "
        if object_type == "1"
        else "\nСколько пустых папок создать? "
    )
    count = read_positive_integer(count_prompt)

    extension = ""
    if object_type == "1":
        extension = input(
            "\nВведите расширение (например, .txt): "
        ).strip()

        if not extension:
            print("Расширение не может быть пустым!")
            return

        if not extension.startswith("."):
            extension = "." + extension

        if not is_valid_extension(extension):
            print("Некорректное расширение!")
            return

    name_labels = (
        ("файла", "файлов")
        if object_type == "1"
        else ("папки", "папок")
    )
    names = collect_names(count, *name_labels)
    if names is None:
        return

    if object_type == "1":
        # Проверяем длину имени целиком, включая расширение.
        for file_name in names:
            full_name = file_name + extension
            if len(full_name) > MAX_COMPONENT_LENGTH:
                print(
                    f"Слишком длинное имя файла: {full_name}. "
                    f"Максимум — {MAX_COMPONENT_LENGTH} символов "
                    "вместе с расширением."
                )
                return

    base_folder = choose_base_folder()
    if is_path_too_long(base_folder):
        print(
            "Слишком длинный путь к основной папке. "
            f"Максимум — {MAX_PATH_LENGTH} символов."
        )
        return

    try:
        os.makedirs(base_folder, exist_ok=True)
        if not os.path.isdir(base_folder):
            print("Указанный путь не является папкой!")
            return
    except (OSError, ValueError) as error:
        print(f"Не удалось создать основную папку: {error}")
        return

    if object_type == "2":
        folder_paths = [os.path.join(base_folder, name) for name in names]
        if not validate_target_paths(folder_paths, "папки"):
            return

        print("\nСоздать дополнительные папки внутри каждой из этих папок?")
        print("1. Да, создать одинаковый набор подпапок в каждой папке")
        print("2. Нет, создать только выбранные папки")
        nested_choice = input("\nВаш выбор: ").strip()

        subfolder_names = []
        nested_total = 0
        if nested_choice == "1":
            subfolder_count = read_positive_integer(
                "\nСколько дополнительных папок создать внутри каждой папки? "
            )
            subfolder_names = collect_names(
                subfolder_count, "вложенной папки", "вложенных папок"
            )
            if subfolder_names is None:
                return

            nested_total = count * subfolder_count

        elif nested_choice != "2":
            print("Неверный выбор!")
            return

        total = count + nested_total
        if not confirm_total_operations(total):
            print("Создание отменено.")
            return

        if subfolder_names:
            nested_paths = (
                os.path.join(parent_path, subfolder_name)
                for parent_path in folder_paths
                for subfolder_name in subfolder_names
            )
            if not validate_target_paths(nested_paths, "вложенной папки"):
                return

        print(f"\nСоздание папок в: {base_folder}")
        parent_created, parent_skipped, parent_errors = create_empty_folders(
            names, base_folder
        )

        # Вложенные папки создаются во всех доступных папках, в том числе
        # в тех, которые уже существовали до запуска программы.
        available_parent_paths = [
            path for path in folder_paths if os.path.isdir(path)
        ]
        nested_created = nested_skipped = nested_errors = 0
        if subfolder_names and available_parent_paths:
            print("\nСоздание вложенных папок:")
            nested_created, nested_skipped, nested_errors = (
                create_subfolders_in_each_parent(
                    available_parent_paths, subfolder_names
                )
            )

        not_attempted_nested = (
            (count - len(available_parent_paths)) * len(subfolder_names)
        )
        created = parent_created + nested_created
        skipped = parent_skipped + nested_skipped
        errors = parent_errors + nested_errors
        object_description = "папок"

        print("\nСтатистика верхнего уровня:")
        print(f"Создано: {parent_created} из {count}")
        print(f"Пропущено: {parent_skipped}")
        print(f"Ошибок: {parent_errors}")

        if subfolder_names:
            planned_nested = count * len(subfolder_names)
            attempted_nested = len(available_parent_paths) * len(subfolder_names)
            print("\nСтатистика вложенных папок:")
            print(f"Создано: {nested_created} из {planned_nested}")
            print(f"Пропущено: {nested_skipped}")
            print(f"Ошибок: {nested_errors}")
            if not_attempted_nested:
                print(
                    "Не выполнено из-за отсутствия родительской папки: "
                    f"{not_attempted_nested}"
                )

        destination_errors = 0
        file_errors = 0

    else:
        print("\nСоздать одинаковый набор файлов в нескольких папках?")
        print(
            "1. Да — создать несколько папок и поместить в каждую "
            "все выбранные файлы"
        )
        print("2. Нет — создать все файлы в одной выбранной папке")
        separate_choice = input("\nВаш выбор: ").strip()

        destination_errors = 0
        created_folders = 0
        reused_folders = 0

        if separate_choice == "1":
            folder_count = read_positive_integer(
                "\nСколько папок назначения создать? "
            )
            destination_names = collect_names(
                folder_count, "папки назначения", "папок назначения"
            )
            if destination_names is None:
                return

            requested_total = count * folder_count
            if not confirm_total_operations(requested_total):
                print("Создание отменено.")
                return

            requested_folder_paths = [
                os.path.join(base_folder, name)
                for name in destination_names
            ]
            requested_file_paths = (
                os.path.join(folder_path, file_name + extension)
                for folder_path in requested_folder_paths
                for file_name in names
            )
            if not validate_target_paths(
                requested_folder_paths, "папки назначения"
            ):
                return
            if not validate_target_paths(requested_file_paths, "файла"):
                return

            target_folders = []
            destination_detail_count = 0
            destination_progress_interval = get_progress_interval(folder_count)

            for destination_processed, (folder_name, folder_path) in enumerate(
                zip(destination_names, requested_folder_paths), start=1
            ):
                try:
                    existed = os.path.isdir(folder_path)
                    os.makedirs(folder_path, exist_ok=True)
                    if not os.path.isdir(folder_path):
                        raise NotADirectoryError(
                            f"Путь не является папкой: {folder_path}"
                        )

                    target_folders.append(folder_path)
                    if existed:
                        reused_folders += 1
                        if destination_detail_count < MAX_DETAIL_MESSAGES:
                            print(
                                "[ИСПОЛЬЗУЕТСЯ СУЩЕСТВУЮЩАЯ ПАПКА] "
                                f"{folder_name}"
                            )
                            destination_detail_count += 1
                    else:
                        created_folders += 1
                        if destination_detail_count < MAX_DETAIL_MESSAGES:
                            print(f"[СОЗДАНА ПАПКА НАЗНАЧЕНИЯ] {folder_name}")
                            destination_detail_count += 1

                except (OSError, ValueError) as error:
                    destination_errors += 1
                    if destination_detail_count < MAX_DETAIL_MESSAGES:
                        print(f"[ОШИБКА ПАПКИ] {folder_name}: {error}")
                        destination_detail_count += 1

                if (
                    destination_processed % destination_progress_interval == 0
                    or destination_processed == folder_count
                ):
                    print(
                        f"[ПРОГРЕСС ПАПОК] {destination_processed}/{folder_count}; "
                        f"создано: {created_folders}; "
                        f"использовано: {reused_folders}; "
                        f"ошибок: {destination_errors}"
                    )

            if folder_count > destination_detail_count:
                print(
                    "Дополнительные папки без подробного вывода: "
                    f"{folder_count - destination_detail_count}"
                )

            if not target_folders:
                print("Не удалось подготовить ни одной папки назначения.")
            else:
                print(
                    "\nОдинаковый набор файлов будет создан в каждой "
                    "подготовленной папке назначения."
                )
                print(f"Файлов в каждой папке: {len(names)}")
                print(f"Всего запланировано файлов: {requested_total}")
                print("Имена и нумерация во всех папках будут одинаковыми.")

            total = requested_total

        elif separate_choice == "2":
            target_folders = [base_folder]
            total = count
            if not confirm_total_operations(total):
                print("Создание отменено.")
                return

            file_paths = (
                os.path.join(base_folder, file_name + extension)
                for file_name in names
            )
            if not validate_target_paths(file_paths, "файла"):
                return

        else:
            print("Неверный выбор!")
            return

        attempted_total = len(names) * len(target_folders)
        created, skipped, file_errors = create_files_in_folders(
            names, extension, target_folders
        )
        errors = destination_errors + file_errors
        object_description = "файлов"

        if separate_choice == "1":
            print(
                "\nПапок назначения создано: "
                f"{created_folders}; использовано существующих: "
                f"{reused_folders}; ошибок создания папок: "
                f"{destination_errors}"
            )
            if attempted_total < total:
                print(
                    "Не выполнено операций из-за ошибок подготовки папок: "
                    f"{total - attempted_total}"
                )

    print("\n" + "=" * 50)
    print(f"Готово! Создано {object_description}: {created} из {total}")
    print(f"Пропущено: {skipped}")
    if object_type == "1":
        print(f"Ошибок создания папок назначения: {destination_errors}")
        print(f"Ошибок создания файлов: {file_errors}")
    print(f"Ошибок всего: {errors}")
    print("=" * 50)


if __name__ == "__main__":
    try:
        create_files_or_folders()
    except KeyboardInterrupt:
        print("\n\nПрограмма прервана пользователем.")
        print("Уже созданные файлы и папки сохранены.")
