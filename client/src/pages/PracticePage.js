import React, { useState, useEffect } from "react";
import Select from "react-select";
import axiosInstance from "../api/axiosInstance";

const PracticePage = ({ fetch_venues, venueList, fetch_events, eventList }) => {
  const [formData, setFormData] = useState({
    title: "",
    description: "",
    venue_id: "",
    start_time: "",
    end_time: "",
  });

  const [editEvent, setEditEvent] = useState(null);
  const [displayForm, setDisplayForm] = useState(false);

  // ✅ react-select options
  const venueOptions = venueList.map((venue) => ({
    value: venue.id,
    label: venue.name,
  }));

  // ✅ react-select selected value
  const selectedVenue =
    venueOptions.find((option) => option.value === formData.venue_id) || null;

  // ✅ preload form when editing
  useEffect(() => {
    if (editEvent) {
      setFormData({
        title: editEvent.title || "",
        description: editEvent.description || "",
        venue_id: editEvent.venue_id || "",
        start_time: editEvent.start_time || "",
        end_time: editEvent.end_time || "",
      });
    }
  }, [editEvent]);

  const handleVenueChange = (option) => {
    setFormData((prev) => ({
      ...prev,
      venue_id: option ? option.value : "",
    }));
  };

  const handle_change = (e) => {
    const { name, value } = e.target;
    setFormData((prev) => ({ ...prev, [name]: value }));
  };

  const handle_submit = async (e) => {
    e.preventDefault();

    try {
      let response;

      if (!editEvent) {
        response = await axiosInstance.post(
          "/api/events/",
          formData,
          { withCredentials: true }
        );
      } else {
        response = await axiosInstance.patch(
          `/api/events/${editEvent.id}`,
          formData,
          { withCredentials: true }
        );
      }

      console.log(response.data.message);

      // ✅ refresh list
      fetch_events();

      // ✅ reset UI
      setDisplayForm(false);
      setEditEvent(null);
      setFormData({
        title: "",
        description: "",
        venue_id: "",
        start_time: "",
        end_time: "",
      });
    } catch (err) {
      console.log(err.response?.data);
    }
  };

  const handleDelete = async (eventId) => {
    try {
      const response = await axiosInstance.delete(
        `/api/events/${eventId}`,
        { withCredentials: true }
      );
      console.log(response.data.message);
      fetch_events();
    } catch (error) {
      console.log(error.response?.data);
    }
  };

  return (
    <div>
      <button
        onClick={() => {
          setDisplayForm(true);
          setEditEvent(null);
          setFormData({
            title: "",
            description: "",
            venue_id: "",
            start_time: "",
            end_time: "",
          });
        }}
      >
        Create Event
      </button>

      {/* ================= Event List ================= */}
      <div className="eventlist">
        {eventList.map((event) => (
          <div className="event" key={event.id}>
            <p>{event.title}</p>
            <p>{event.description}</p>
            <p>
              {
                venueList.find(
                  (venue) => venue.id === event.venue_id
                )?.name
              }
            </p>
            <p>{event.start_time}</p>
            <p>{event.end_time}</p>

            <button
              onClick={() => {
                setDisplayForm(true);
                setEditEvent(event);
              }}
            >
              Edit Event
            </button>

            <button onClick={() => handleDelete(event.id)}>
              Delete Event
            </button>
          </div>
        ))}
      </div>

      {/* ================= Create Event ================= */}
      {displayForm && !editEvent && (
        <div className="createevent">
          <h2>Create Event</h2>
          <form onSubmit={handle_submit}>
            <input
              type="text"
              name="title"
              placeholder="Title"
              value={formData.title}
              onChange={handle_change}
            />

            <input
              type="text"
              name="description"
              placeholder="Description"
              value={formData.description}
              onChange={handle_change}
            />

            <Select
              options={venueOptions}
              value={selectedVenue}
              onChange={handleVenueChange}
              placeholder="Select venue..."
              isClearable
            />

            <input
              type="date"
              name="start_time"
              value={formData.start_time}
              onChange={handle_change}
            />

            <input
              type="date"
              name="end_time"
              value={formData.end_time}
              onChange={handle_change}
            />

            <button type="submit">Create</button>
          </form>
        </div>
      )}

      {/* ================= Edit Event ================= */}
      {displayForm && !!editEvent && (
        <div className="editevent">
          <h2>Edit Event</h2>
          <form onSubmit={handle_submit}>
            <input
              type="text"
              name="title"
              value={formData.title}
              onChange={handle_change}
            />

            <input
              type="text"
              name="description"
              value={formData.description}
              onChange={handle_change}
            />

            <Select
              options={venueOptions}
              value={selectedVenue}
              onChange={handleVenueChange}
              placeholder="Select venue..."
              isClearable
            />

            <input
              type="date"
              name="start_time"
              value={formData.start_time}
              onChange={handle_change}
            />

            <input
              type="date"
              name="end_time"
              value={formData.end_time}
              onChange={handle_change}
            />

            <button type="submit">Update</button>
          </form>
        </div>
      )}
    </div>
  );
};

export default PracticePage;
