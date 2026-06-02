from datetime import datetime

class DuplicateResourceError(Exception):
    """Wyjątek rzucany, gdy próbuje się dodać zasób, który już istnieje."""
    pass

class NotFoundError(Exception):
    """Wyjątek rzucany, gdy nie znaleziono żądanego zasobu."""
    pass

class SeatAlreadyTakenError(Exception):
    """Wyjątek rzucany, gdy miejsce jest już zarezerwowane."""
    pass

class InvalidSeatError(Exception):
    """Wyjątek rzucany, gdy podany numer miejsca jest nieprawidłowy."""
    pass

class InvalidStateError(Exception):
    """Wyjątek rzucany, gdy stan obiektu nie pozwala na wykonanie operacji."""
    pass


class Movie:
    def __init__(self, movie_id: int, title: str, duration_minutes: int, genre: str):
        self.movie_id = movie_id
        self.title = title
        self.duration_minutes = duration_minutes
        self.genre = genre


class Showtime:
    def __init__(self, showtime_id: int, movie_id: int, show_time: datetime, total_seats: int = 50):
        self.showtime_id = showtime_id
        self.movie_id = movie_id
        self.show_time = show_time
        self.total_seats = total_seats
        self.reserved_seats = set()

    def get_available_seats(self) -> list:
        return [seat for seat in range(1, self.total_seats + 1) if seat not in self.reserved_seats]


class Reservation:
    def __init__(self, reservation_id: int, showtime_id: int, user_id: int, seat_number: int):
        self.reservation_id = reservation_id
        self.showtime_id = showtime_id
        self.user_id = user_id
        self.seat_number = seat_number
        self.status = "Confirmed"  # Możliwe stany: "Confirmed", "Cancelled"


class CinemaService:
    def __init__(self):
        self.movies = {}
        self.showtimes = {}
        self.reservations = {}
        self.next_movie_id = 1
        self.next_showtime_id = 1
        self.next_reservation_id = 1

    def add_new_movie(self, title: str, duration_minutes: int, genre: str) -> dict:
        """Funkcja 1: Dodawanie nowego filmu do bazy danych."""
        if not title or title.strip() == "":
            raise ValueError("Tytuł filmu nie może być pusty.")
        if duration_minutes <= 0:
            raise ValueError("Czas trwania filmu musi być większy niż 0.")

        for movie in self.movies.values():
            if movie.title.lower() == title.strip().lower():
                raise DuplicateResourceError(f"Film o tytule '{movie.title}' już istnieje.")
        
        movie_id = self.next_movie_id
        new_movie = Movie(movie_id, title.strip(), duration_minutes, genre)
        self.movies[movie_id] = new_movie
        self.next_movie_id += 1
        
        return {
            "movie_id": movie_id,
            "title": new_movie.title,
            "duration_minutes": new_movie.duration_minutes,
            "genre": new_movie.genre
        }

    def get_available_seats(self, showtime_id: int) -> list:
        """Funkcja 2: Pobieranie listy wolnych miejsc na dany seans."""
        if showtime_id not in self.showtimes:
            raise NotFoundError(f"Seans o ID {showtime_id} nie istnieje.")
        return self.showtimes[showtime_id].get_available_seats()

    def make_reservation(self, showtime_id: int, seat_number: int, user_id: int) -> int:
        """Funkcja 3: Tworzenie nowej rezerwacji miejsca na seans."""
        if not user_id:
            raise ValueError("ID użytkownika musi być określone.")
        if showtime_id not in self.showtimes:
            raise NotFoundError(f"Seans o ID {showtime_id} nie istnieje.")
        
        showtime = self.showtimes[showtime_id]
        
        if seat_number < 1 or seat_number > showtime.total_seats:
            raise InvalidSeatError(f"Numer miejsca musi być w przedziale 1-{showtime.total_seats}.")
        if seat_number in showtime.reserved_seats:
            raise SeatAlreadyTakenError(f"Miejsce numer {seat_number} jest już zajęte.")
        
        reservation_id = self.next_reservation_id
        new_reservation = Reservation(reservation_id, showtime_id, user_id, seat_number)
        
        self.reservations[reservation_id] = new_reservation
        showtime.reserved_seats.add(seat_number)
        self.next_reservation_id += 1
        
        return reservation_id

    def cancel_reservation(self, reservation_id: int, user_id: int) -> bool:
        """Funkcja 4: Anulowanie istniejącej rezerwacji przez użytkownika."""
        if reservation_id not in self.reservations:
            return False
            
        reservation = self.reservations[reservation_id]
        
        if reservation.user_id != user_id:
            raise PermissionError("Brak uprawnień do anulowania tej rezerwacji.")
        if reservation.status == "Cancelled":
            raise InvalidStateError("Ta rezerwacja została już wcześniej anulowana.")
            
        reservation.status = "Cancelled"
        showtime = self.showtimes[reservation.showtime_id]
        showtime.reserved_seats.remove(reservation.seat_number)
        return True

    def calculate_order_total(self, base_price: float, quantity: int, discount_code: str = None) -> float:
        """Funkcja 5: Obliczanie końcowej ceny zamówienia z uwzględnieniem rabatów."""
        if quantity <= 0:
            raise ValueError("Ilość biletów musi być większa niż zero.")
        if base_price < 0:
            raise ValueError("Cena bazowa biletów nie może być ujemna.")
            
        total = base_price * quantity
        if discount_code == "STUDENT":
            total *= 0.80  # 20% zniżki studenckiej
            
        return round(total, 2)
