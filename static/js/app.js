// StayBook - Marketplace Reservation System Frontend

const API_BASE = '/api';

// Application State
const state = {
    currentUser: null,
    currentView: 'home',
    searchParams: {
        city: '',
        checkIn: '',
        checkOut: ''
    },
    rooms: [],
    hostRooms: [],
    guestBookings: [],
    hostBookings: []
};

// API Client
const api = {
    async request(endpoint, options = {}) {
        const url = `${API_BASE}${endpoint}`;
        const config = {
            headers: {
                'Content-Type': 'application/json',
            },
            ...options
        };

        try {
            const response = await fetch(url, config);
            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || 'An error occurred');
            }

            return data;
        } catch (error) {
            console.error('API Error:', error);
            throw error;
        }
    },

    // Users
    async createUser(userData) {
        return this.request('/users', {
            method: 'POST',
            body: JSON.stringify(userData)
        });
    },

    async getUser(userId) {
        return this.request(`/users/${userId}`);
    },

    async getUserByEmail(email) {
        // Search through a simple lookup - in a real app this would be an auth endpoint
        const response = await fetch(`${API_BASE}/users/1`);
        if (!response.ok) return null;
        const user = await response.json();
        return user.email === email ? user : null;
    },

    // Rooms
    async searchRooms(city, checkIn, checkOut) {
        const params = new URLSearchParams({
            city,
            check_in_date: checkIn,
            check_out_date: checkOut
        });
        return this.request(`/rooms/search?${params}`);
    },

    async getRoom(roomId) {
        return this.request(`/rooms/${roomId}`);
    },

    async createRoom(roomData) {
        return this.request('/rooms', {
            method: 'POST',
            body: JSON.stringify(roomData)
        });
    },

    async deactivateRoom(roomId, hostId) {
        return this.request(`/rooms/${roomId}?host_id=${hostId}`, {
            method: 'DELETE'
        });
    },

    // Bookings
    async createBooking(bookingData) {
        return this.request('/bookings', {
            method: 'POST',
            body: JSON.stringify(bookingData)
        });
    },

    async cancelBooking(bookingId, userId) {
        return this.request(`/bookings/${bookingId}?user_id=${userId}`, {
            method: 'DELETE'
        });
    },

    async getGuestBookings(guestId) {
        return this.request(`/bookings/guests/${guestId}`);
    },

    async getHostBookings(hostId) {
        return this.request(`/bookings/hosts/${hostId}`);
    }
};

// Application
const app = {
    init() {
        this.loadUserFromStorage();
        this.setMinDates();
        this.setupDateListeners();
    },

    loadUserFromStorage() {
        const savedUser = localStorage.getItem('staybook_user');
        if (savedUser) {
            state.currentUser = JSON.parse(savedUser);
            this.updateUIForUser();
        }
    },

    saveUserToStorage() {
        if (state.currentUser) {
            localStorage.setItem('staybook_user', JSON.stringify(state.currentUser));
        } else {
            localStorage.removeItem('staybook_user');
        }
    },

    setMinDates() {
        const today = new Date().toISOString().split('T')[0];
        const checkInEl = document.getElementById('search-checkin');
        const checkOutEl = document.getElementById('search-checkout');

        if (checkInEl) checkInEl.min = today;
        if (checkOutEl) checkOutEl.min = today;
    },

    setupDateListeners() {
        const bookingCheckIn = document.getElementById('booking-checkin');
        const bookingCheckOut = document.getElementById('booking-checkout');

        if (bookingCheckIn && bookingCheckOut) {
            bookingCheckIn.addEventListener('change', () => this.updateBookingSummary());
            bookingCheckOut.addEventListener('change', () => this.updateBookingSummary());
        }
    },

    // Navigation
    navigate(view) {
        state.currentView = view;

        // Hide all views
        document.querySelectorAll('.view').forEach(v => v.style.display = 'none');

        // Show requested view
        const viewEl = document.getElementById(`${view}-view`);
        if (viewEl) {
            viewEl.style.display = 'block';
        }

        // Load data for specific views
        if (view === 'my-bookings' && state.currentUser) {
            this.loadGuestBookings();
        } else if (view === 'host-dashboard' && state.currentUser) {
            this.loadHostData();
        }
    },

    // Auth
    async register(event) {
        event.preventDefault();

        const name = document.getElementById('reg-name').value;
        const email = document.getElementById('reg-email').value;
        const userType = document.getElementById('reg-type').value;

        try {
            const user = await api.createUser({
                name,
                email,
                user_type: userType
            });

            state.currentUser = user;
            this.saveUserToStorage();
            this.updateUIForUser();
            this.hideModal('auth-modal');
            this.showToast(`Welcome, ${user.name}!`, 'success');

            // Reset form
            document.getElementById('register-form').reset();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    async login(event) {
        event.preventDefault();

        const email = document.getElementById('login-email').value;

        try {
            // In a real app, this would validate credentials
            // For demo, we'll try to find user by iterating through IDs
            let user = null;
            for (let id = 1; id <= 100; id++) {
                try {
                    const u = await api.getUser(id);
                    if (u.email === email) {
                        user = u;
                        break;
                    }
                } catch {
                    break;
                }
            }

            if (user) {
                state.currentUser = user;
                this.saveUserToStorage();
                this.updateUIForUser();
                this.hideModal('auth-modal');
                this.showToast(`Welcome back, ${user.name}!`, 'success');
                document.getElementById('login-form').reset();
            } else {
                this.showToast('User not found. Please register first.', 'error');
            }
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    logout() {
        state.currentUser = null;
        this.saveUserToStorage();
        this.updateUIForUser();
        this.navigate('home');
        this.showToast('You have been logged out', 'success');
    },

    updateUIForUser() {
        const loginBtn = document.getElementById('login-btn');
        const userInfo = document.getElementById('user-info');
        const userName = document.getElementById('user-name');
        const navMyBookings = document.getElementById('nav-my-bookings');
        const navHostDashboard = document.getElementById('nav-host-dashboard');

        if (state.currentUser) {
            loginBtn.style.display = 'none';
            userInfo.style.display = 'flex';
            userName.textContent = state.currentUser.name;

            // Show relevant nav items based on user type
            if (state.currentUser.user_type === 'guest') {
                navMyBookings.style.display = 'block';
                navHostDashboard.style.display = 'none';
            } else if (state.currentUser.user_type === 'host') {
                navMyBookings.style.display = 'none';
                navHostDashboard.style.display = 'block';
            }
        } else {
            loginBtn.style.display = 'block';
            userInfo.style.display = 'none';
            navMyBookings.style.display = 'none';
            navHostDashboard.style.display = 'none';
        }
    },

    switchAuthTab(tab) {
        const registerForm = document.getElementById('register-form');
        const loginForm = document.getElementById('login-form');
        const tabs = document.querySelectorAll('.auth-tab');

        tabs.forEach(t => t.classList.remove('active'));

        if (tab === 'register') {
            registerForm.style.display = 'block';
            loginForm.style.display = 'none';
            tabs[0].classList.add('active');
        } else {
            registerForm.style.display = 'none';
            loginForm.style.display = 'block';
            tabs[1].classList.add('active');
        }
    },

    // Search
    async searchRooms(event) {
        event.preventDefault();

        const city = document.getElementById('search-city').value;
        const checkIn = document.getElementById('search-checkin').value;
        const checkOut = document.getElementById('search-checkout').value;

        state.searchParams = { city, checkIn, checkOut };

        try {
            const rooms = await api.searchRooms(city, checkIn, checkOut);
            state.rooms = rooms;
            this.renderSearchResults();
            this.navigate('results');
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    searchCity(city) {
        document.getElementById('search-city').value = city;

        // Set default dates (tomorrow to day after)
        const tomorrow = new Date();
        tomorrow.setDate(tomorrow.getDate() + 1);
        const dayAfter = new Date();
        dayAfter.setDate(dayAfter.getDate() + 3);

        document.getElementById('search-checkin').value = tomorrow.toISOString().split('T')[0];
        document.getElementById('search-checkout').value = dayAfter.toISOString().split('T')[0];

        // Submit the form
        document.querySelector('.search-form').dispatchEvent(new Event('submit'));
    },

    renderSearchResults() {
        const grid = document.getElementById('results-grid');
        const noResults = document.getElementById('no-results');
        const title = document.getElementById('results-title');

        title.textContent = `${state.rooms.length} stays in ${state.searchParams.city}`;

        if (state.rooms.length === 0) {
            grid.innerHTML = '';
            noResults.style.display = 'block';
            return;
        }

        noResults.style.display = 'none';
        grid.innerHTML = state.rooms.map(room => this.renderRoomCard(room, false)).join('');
    },

    renderRoomCard(room, isHost = false) {
        const actions = isHost
            ? `<button class="btn btn-danger btn-sm" onclick="app.deactivateRoom(${room.id})">Deactivate</button>`
            : `<button class="btn btn-primary" onclick="app.openBookingModal(${room.id}, '${room.city}', ${room.price})">Book Now</button>`;

        const status = isHost
            ? `<span class="room-status ${room.is_active ? 'active' : 'inactive'}">${room.is_active ? 'Active' : 'Inactive'}</span>`
            : '';

        return `
            <div class="room-card">
                <div class="room-image">&#127968;</div>
                <div class="room-info">
                    <div class="room-city">${room.city}</div>
                    ${status}
                    <div class="room-price">$${parseFloat(room.price).toFixed(2)} <span>/ night</span></div>
                    ${room.is_active !== false ? actions : ''}
                </div>
            </div>
        `;
    },

    // Booking
    openBookingModal(roomId, city, price) {
        if (!state.currentUser) {
            this.showToast('Please sign in to book a room', 'error');
            this.showModal('auth-modal');
            return;
        }

        if (state.currentUser.user_type !== 'guest') {
            this.showToast('Only guests can book rooms', 'error');
            return;
        }

        document.getElementById('booking-room-id').value = roomId;
        document.getElementById('booking-room-city').textContent = `Room in ${city}`;
        document.getElementById('booking-room-price').textContent = parseFloat(price).toFixed(2);
        document.getElementById('summary-price').textContent = parseFloat(price).toFixed(2);

        // Pre-fill dates from search
        if (state.searchParams.checkIn) {
            document.getElementById('booking-checkin').value = state.searchParams.checkIn;
        }
        if (state.searchParams.checkOut) {
            document.getElementById('booking-checkout').value = state.searchParams.checkOut;
        }

        // Set min dates
        const today = new Date().toISOString().split('T')[0];
        document.getElementById('booking-checkin').min = today;
        document.getElementById('booking-checkout').min = today;

        this.updateBookingSummary();
        this.showModal('booking-modal');
    },

    updateBookingSummary() {
        const checkIn = document.getElementById('booking-checkin').value;
        const checkOut = document.getElementById('booking-checkout').value;
        const pricePerNight = parseFloat(document.getElementById('booking-room-price').textContent);

        if (checkIn && checkOut) {
            const start = new Date(checkIn);
            const end = new Date(checkOut);
            const nights = Math.max(0, Math.ceil((end - start) / (1000 * 60 * 60 * 24)));

            document.getElementById('summary-nights').textContent = nights;
            document.getElementById('summary-total').textContent = (pricePerNight * nights).toFixed(2);
        }
    },

    async confirmBooking(event) {
        event.preventDefault();

        const roomId = parseInt(document.getElementById('booking-room-id').value);
        const checkIn = document.getElementById('booking-checkin').value;
        const checkOut = document.getElementById('booking-checkout').value;

        try {
            await api.createBooking({
                guest_id: state.currentUser.id,
                room_id: roomId,
                check_in_date: checkIn,
                check_out_date: checkOut
            });

            this.hideModal('booking-modal');
            this.showToast('Booking confirmed! Check My Bookings for details.', 'success');

            // Refresh search results to show updated availability
            if (state.searchParams.city) {
                const rooms = await api.searchRooms(
                    state.searchParams.city,
                    state.searchParams.checkIn,
                    state.searchParams.checkOut
                );
                state.rooms = rooms;
                this.renderSearchResults();
            }
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    // Guest Bookings
    async loadGuestBookings() {
        if (!state.currentUser) return;

        try {
            const bookings = await api.getGuestBookings(state.currentUser.id);
            state.guestBookings = bookings;
            this.renderGuestBookings();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    renderGuestBookings() {
        const list = document.getElementById('guest-bookings-list');
        const noBookings = document.getElementById('no-bookings');

        if (state.guestBookings.length === 0) {
            list.innerHTML = '';
            noBookings.style.display = 'block';
            return;
        }

        noBookings.style.display = 'none';
        list.innerHTML = state.guestBookings.map(booking => this.renderBookingCard(booking, true)).join('');
    },

    renderBookingCard(booking, isGuest = true) {
        const canCancel = booking.status === 'confirmed' && new Date(booking.check_in_date) > new Date();
        const cancelBtn = canCancel
            ? `<button class="btn btn-danger btn-sm" onclick="app.cancelBooking(${booking.id})">Cancel</button>`
            : '';

        return `
            <div class="booking-card">
                <div class="booking-card-info">
                    <h4>Booking #${booking.id}</h4>
                    <p>Room #${booking.room_id}</p>
                </div>
                <div class="booking-dates">
                    <div class="booking-date">
                        <div class="booking-date-label">Check-in</div>
                        <div class="booking-date-value">${this.formatDate(booking.check_in_date)}</div>
                    </div>
                    <div class="booking-date">
                        <div class="booking-date-label">Check-out</div>
                        <div class="booking-date-value">${this.formatDate(booking.check_out_date)}</div>
                    </div>
                </div>
                <span class="booking-status ${booking.status}">${booking.status}</span>
                ${cancelBtn}
            </div>
        `;
    },

    async cancelBooking(bookingId) {
        if (!confirm('Are you sure you want to cancel this booking?')) return;

        try {
            await api.cancelBooking(bookingId, state.currentUser.id);
            this.showToast('Booking cancelled successfully', 'success');

            // Refresh bookings
            if (state.currentUser.user_type === 'guest') {
                this.loadGuestBookings();
            } else {
                this.loadHostData();
            }
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    // Host Dashboard
    async loadHostData() {
        if (!state.currentUser) return;

        try {
            // Load host's rooms by searching all cities
            // In a real app, there would be a dedicated endpoint
            const cities = ['New York', 'Los Angeles', 'San Francisco', 'Miami', 'Chicago', 'Seattle'];
            const tomorrow = new Date();
            tomorrow.setDate(tomorrow.getDate() + 1);
            const nextYear = new Date();
            nextYear.setFullYear(nextYear.getFullYear() + 1);

            // For demo, we'll just search common cities
            let allRooms = [];
            for (const city of cities) {
                try {
                    const rooms = await api.searchRooms(
                        city,
                        tomorrow.toISOString().split('T')[0],
                        nextYear.toISOString().split('T')[0]
                    );
                    allRooms = [...allRooms, ...rooms];
                } catch {
                    // Ignore errors for cities with no rooms
                }
            }

            // Filter to only this host's rooms
            state.hostRooms = allRooms.filter(r => r.host_id === state.currentUser.id);

            // Load bookings
            const bookings = await api.getHostBookings(state.currentUser.id);
            state.hostBookings = bookings;

            this.renderHostRooms();
            this.renderHostBookings();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    renderHostRooms() {
        const list = document.getElementById('host-rooms-list');
        const noRooms = document.getElementById('no-host-rooms');

        if (state.hostRooms.length === 0) {
            list.innerHTML = '';
            noRooms.style.display = 'block';
            return;
        }

        noRooms.style.display = 'none';
        list.innerHTML = state.hostRooms.map(room => this.renderRoomCard(room, true)).join('');
    },

    renderHostBookings() {
        const list = document.getElementById('host-bookings-list');
        const noBookings = document.getElementById('no-host-bookings');

        if (state.hostBookings.length === 0) {
            list.innerHTML = '';
            noBookings.style.display = 'block';
            return;
        }

        noBookings.style.display = 'none';
        list.innerHTML = state.hostBookings.map(booking => this.renderBookingCard(booking, false)).join('');
    },

    switchDashboardTab(tab) {
        const roomsTab = document.getElementById('host-rooms-tab');
        const bookingsTab = document.getElementById('host-bookings-tab');
        const tabs = document.querySelectorAll('.tab-btn');

        tabs.forEach(t => t.classList.remove('active'));

        if (tab === 'rooms') {
            roomsTab.style.display = 'block';
            bookingsTab.style.display = 'none';
            tabs[0].classList.add('active');
        } else {
            roomsTab.style.display = 'none';
            bookingsTab.style.display = 'block';
            tabs[1].classList.add('active');
        }
    },

    async addRoom(event) {
        event.preventDefault();

        if (!state.currentUser || state.currentUser.user_type !== 'host') {
            this.showToast('Only hosts can add rooms', 'error');
            return;
        }

        const city = document.getElementById('room-city').value;
        const price = document.getElementById('room-price').value;

        try {
            await api.createRoom({
                host_id: state.currentUser.id,
                city,
                price
            });

            this.hideModal('add-room-modal');
            this.showToast('Room added successfully!', 'success');
            document.getElementById('add-room-form').reset();

            // Refresh host data
            this.loadHostData();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    async deactivateRoom(roomId) {
        if (!confirm('Are you sure you want to deactivate this room?')) return;

        try {
            await api.deactivateRoom(roomId, state.currentUser.id);
            this.showToast('Room deactivated', 'success');
            this.loadHostData();
        } catch (error) {
            this.showToast(error.message, 'error');
        }
    },

    // Modals
    showModal(modalId) {
        document.getElementById(modalId).classList.add('active');
    },

    hideModal(modalId) {
        document.getElementById(modalId).classList.remove('active');
    },

    // Toast Notifications
    showToast(message, type = 'info') {
        const toast = document.getElementById('toast');
        toast.textContent = message;
        toast.className = `toast ${type} show`;

        setTimeout(() => {
            toast.classList.remove('show');
        }, 3000);
    },

    // Utilities
    formatDate(dateStr) {
        const date = new Date(dateStr);
        return date.toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric'
        });
    }
};

// Initialize app when DOM is ready
document.addEventListener('DOMContentLoaded', () => app.init());

// Close modals when clicking outside
document.addEventListener('click', (e) => {
    if (e.target.classList.contains('modal')) {
        e.target.classList.remove('active');
    }
});
