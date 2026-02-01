import { React, useState, useEffect } from "react";
import axiosInstance from "./api/axiosInstance";
import { BrowserRouter as Router, Routes, Route } from "react-router-dom";
import Login from "./pages/Login"
import Register from "./pages/Register"
import PracticePage from "./pages/PracticePage"

function App() {
  const [user, setUser] = useState(null);
  const [venueList, setVenueList] = useState([]);
  const [eventList, setEventList] = useState([]);

  const fetch_user_details = async() => {
    try{
      const response = await axiosInstance.get("/api/auth/profile");
      setUser(response.data.data);
      console.log("User details fetched successfully!")
    }
    catch(err){
      console.error("User either not logged in or the token has expired");
      setUser(null);
    }
  }

  const fetch_venues = async() => {
    try{
      const response = await axiosInstance.get("/api/venues");
      setVenueList(response.data.data);
      console.log("Venues fetched successfully!")
    }
    catch(err){
      console.error("error fetching venues");
      setVenueList([]);
    }
  }

  const fetch_events = async() => {
    try{
      const response = await axiosInstance.get("/api/events");
      setEventList(response.data.data);
      console.log("Events fetched successfully!")
    }
    catch(err){
      console.error("error fetching events");
      setEventList([]);
    }
  }

  useEffect(() => {
    fetch_venues();
    fetch_events();
  }, [user])

  useEffect(() => {
    fetch_user_details();
  }, [])

  return (
    <Router>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/register" element={<Register />} />
        <Route path="/" element={<PracticePage fetch_events={fetch_events} eventList={eventList} fetch_venues={fetch_venues} venueList={venueList}/>} />
      </Routes>
    </Router>
  );
}

export default App;
