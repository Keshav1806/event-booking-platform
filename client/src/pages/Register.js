import React, { useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";

const Register = () => {
    const [formData, setFormData] = useState({
        username: "",
        email: "",
        password: "",
        role: "",
        profile_bio: "",
    })
    
    const navigate = useNavigate();
    const handleChange = (e) => {
        const {name, value} = e.target;
        setFormData(prev => ({...prev, [name]: value}));
    }

    const handleSubmit = async(e) => {
        e.preventDefault();
        try{
            const response = await axios.post("http://localhost:5003/api/auth/register", formData);
            console.log(response.data.message);
            navigate("/login");
        } 
        catch(err){
            console.log(err.response?.data);
        } 
        finally{
            console.log("Request completed!");
        }
    }

    return (
        <div>
            <h2>Create Account</h2>
            <p>Sign up to get started</p>
            <form onSubmit={handleSubmit}>
                <input type="text" name="username" placeholder="enter username" onChange={handleChange} value={formData.username} />
                <input type="email" name="email" placeholder="enter email" onChange={handleChange} value={formData.email} />
                <input type="password" name="password" placeholder="enter password" onChange={handleChange} value={formData.password} />
                <select name="role" onChange={handleChange} value={formData.role}>
                    <option value="user">User</option>
                    <option value="organizer">Organizer</option>
                    <option value="admin">Admin</option>
                </select>
                <input type="text" name="profile_bio" placeholder="enter profile bio" onChange={handleChange} value={formData.profile_bio} />
                <button type="submit">Register</button>
            </form>
            <p>Already have an account? <a href="/login">Login</a></p>
        </div>
    )
}

export default Register
