import pytest
from datetime import datetime
from cinema_system import (
    CinemaService, Showtime, DuplicateResourceError, NotFoundError,
    SeatAlreadyTakenError, InvalidSeatError, InvalidStateError
)

@pytest.fixture
def cinema_service():
    """Fixture przygotowujący świeżą instancję serwisu i przykładowy seans przed każdym testem."""
    service = CinemaService()
    # Ręcznie dodajemy seans testowy o ID=1, powiązany z filmem o ID=10, posiadający 10 miejsc
    service.showtimes[1] = Showtime(showtime_id=1, movie_id=10, show_time=datetime(2025, 6, 1, 18, 0), total_seats=10)
    return service


# ==========================================
# TESTY DLA FUNKCJI 1: add_new_movie
# ==========================================

def test_add_new_movie_success(cinema_service):
    """Test 1.1: Poprawne dodanie nowego filmu do bazy danych."""
    result = cinema_service.add_new_movie("Incepcja", 148, "Sci-Fi")
    assert result["movie_id"] == 1
    assert result["title"] == "Incepcja"
    assert result["duration_minutes"] == 148
    assert result["genre"] == "Sci-Fi"
    assert len(cinema_service.movies) == 1

def test_add_new_movie_empty_title(cinema_service):
    """Test 1.2: Próba dodania filmu z pustym tytułem rzuca ValueError."""
    with pytest.raises(ValueError, match="Tytuł filmu nie może być pusty."):
        cinema_service.add_new_movie("   ", 120, "Dramat")

def test_add_new_movie_invalid_duration(cinema_service):
    """Test 1.3: Próba dodania filmu z ujemnym czasem trwania rzuca ValueError."""
    with pytest.raises(ValueError, match="Czas trwania filmu musi być większy niż 0."):
        cinema_service.add_new_movie("Interstellar", -5, "Sci-Fi")

def test_add_new_movie_duplicate_error(cinema_service):
    """Test 1.4: Próba dodania filmu, który już istnieje, rzuca DuplicateResourceError."""
    cinema_service.add_new_movie("Gladiator", 155, "Akcja")
    with pytest.raises(DuplicateResourceError, match="Film o tytule 'Gladiator' już istnieje."):
        cinema_service.add_new_movie("gladiator ", 155, "Akcja")


# ==========================================
# TESTY DLA FUNKCJI 2: get_available_seats
# ==========================================

def test_get_available_seats_all_free(cinema_service):
    """Test 2.1: Zwrócenie pełnej listy wolnych miejsc na początku seansu."""
    seats = cinema_service.get_available_seats(showtime_id=1)
    assert len(seats) == 10
    assert seats == [1, 2, 3, 4, 5, 6, 7, 8, 9, 10]

def test_get_available_seats_after_reservation(cinema_service):
    """Test 2.2: Zwrócenie listy miejsc po dokonaniu kilku rezerwacji."""
    cinema_service.make_reservation(showtime_id=1, seat_number=3, user_id=101)
    cinema_service.make_reservation(showtime_id=1, seat_number=7, user_id=102)
    seats = cinema_service.get_available_seats(showtime_id=1)
    assert 3 not in seats
    assert 7 not in seats
    assert len(seats) == 8

def test_get_available_seats_fully_booked(cinema_service):
    """Test 2.3: Zwrócenie pustej listy, gdy wszystkie miejsca są wyprzedane."""
    for seat in range(1, 11):
        cinema_service.make_reservation(showtime_id=1, seat_number=seat, user_id=999)
    seats = cinema_service.get_available_seats(showtime_id=1)
    assert seats == []

def test_get_available_seats_not_found(cinema_service):
    """Test 2.4: Próba pobrania miejsc dla nieistniejącego seansu rzuca NotFoundError."""
    with pytest.raises(NotFoundError, match="Seans o ID 999 nie istnieje."):
        cinema_service.get_available_seats(showtime_id=999)


# ==========================================
# TESTY DLA FUNKCJI 3: make_reservation
# ==========================================

def test_make_reservation_success(cinema_service):
    """Test 3.1: Poprawna rezerwacja wolnego miejsca zwraca unikalne ID."""
    res_id = cinema_service.make_reservation(showtime_id=1, seat_number=5, user_id=202)
    assert res_id == 1
    assert 5 in cinema_service.showtimes[1].reserved_seats

def test_make_reservation_already_taken(cinema_service):
    """Test 3.2: Próba rezerwacji zajętego już miejsca rzuca SeatAlreadyTakenError."""
    cinema_service.make_reservation(showtime_id=1, seat_number=5, user_id=202)
    with pytest.raises(SeatAlreadyTakenError, match="Miejsce numer 5 jest już zajęte."):
        cinema_service.make_reservation(showtime_id=1, seat_number=5, user_id=203)

def test_make_reservation_invalid_seat_number(cinema_service):
    """Test 3.3: Próba rezerwacji nieistniejącego numeru miejsca rzuca InvalidSeatError."""
    with pytest.raises(InvalidSeatError, match="Numer miejsca musi być w przedziale 1-10."):
        cinema_service.make_reservation(showtime_id=1, seat_number=12, user_id=202)

def test_make_reservation_missing_user(cinema_service):
    """Test 3.4: Próba rezerwacji bez podania ID użytkownika rzuca ValueError."""
    with pytest.raises(ValueError, match="ID użytkownika musi być określone."):
        cinema_service.make_reservation(showtime_id=1, seat_number=2, user_id=None)


# ==========================================
# TESTY DLA FUNKCJI 4: cancel_reservation
# ==========================================

def test_cancel_reservation_success(cinema_service):
    """Test 4.1: Poprawne anulowanie rezerwacji zwalnia miejsce i zwraca True."""
    res_id = cinema_service.make_reservation(showtime_id=1, seat_number=4, user_id=505)
    assert 4 in cinema_service.showtimes[1].reserved_seats
    
    success = cinema_service.cancel_reservation(reservation_id=res_id, user_id=505)
    assert success is True
    assert 4 not in cinema_service.showtimes[1].reserved_seats
    assert cinema_service.reservations[res_id].status == "Cancelled"

def test_cancel_reservation_permission_error(cinema_service):
    """Test 4.2: Próba anulowania rezerwacji przez innego użytkownika rzuca PermissionError."""
    res_id = cinema_service.make_reservation(showtime_id=1, seat_number=4, user_id=505)
    with pytest.raises(PermissionError, match="Brak uprawnień do anulowania tej rezerwacji."):
        cinema_service.cancel_reservation(reservation_id=res_id, user_id=999)

def test_cancel_reservation_not_found(cinema_service):
    """Test 4.3: Próba anulowania nieistniejącej rezerwacji bezpiecznie zwraca False."""
    success = cinema_service.cancel_reservation(reservation_id=9999, user_id=505)
    assert success is False

def test_cancel_reservation_already_cancelled(cinema_service):
    """Test 4.4: Ponowna próba anulowania tej samej rezerwacji rzuca InvalidStateError."""
    res_id = cinema_service.make_reservation(showtime_id=1, seat_number=4, user_id=505)
    cinema_service.cancel_reservation(reservation_id=res_id, user_id=505)
    with pytest.raises(InvalidStateError, match="Ta rezerwacja została już wcześniej anulowana."):
        cinema_service.cancel_reservation(reservation_id=res_id, user_id=505)


# ==========================================
# TESTY DLA FUNKCJI 5: calculate_order_total
# ==========================================

def test_calculate_total_regular(cinema_service):
    """Test 5.1: Obliczenie ceny biletów bez zniżki."""
    total = cinema_service.calculate_order_total(base_price=25.00, quantity=3)
    assert total == 75.00

def test_calculate_total_with_student_discount(cinema_service):
    """Test 5.2: Obliczenie ceny biletów z uwzględnieniem zniżki 'STUDENT' (-20%)."""
    total = cinema_service.calculate_order_total(base_price=20.00, quantity=2, discount_code="STUDENT")
    assert total == 32.00  # (20 * 2) * 0.8 = 32.00

def test_calculate_total_invalid_discount_ignored(cinema_service):
    """Test 5.3: Niepoprawny kod rabatowy jest ignorowany, naliczana jest cena standardowa."""
    total = cinema_service.calculate_order_total(base_price=30.00, quantity=2, discount_code="PROMO50")
    assert total == 60.00

def test_calculate_total_invalid_quantity(cinema_service):
    """Test 5.4: Próba podania zerowej lub ujemnej liczby biletów rzuca ValueError."""
    with pytest.raises(ValueError, match="Ilość biletów musi być większa niż zero."):
        cinema_service.calculate_order_total(base_price=25.00, quantity=0)
