import React, { useState } from "react";
import axios from "axios";
import { useNavigate } from "react-router-dom";

const Login = ({setUser}) => {
  const [formData, setFormData] = useState({
        email: "",
        password: "",
    })
    
    const navigate = useNavigate();
    const handleChange = (e) => {
        const {name, value} = e.target;
        setFormData(prev => ({...prev, [name]: value}));
    }

    const handleSubmit = async(e) => {
        e.preventDefault();
        try{
            const response = await axios.post("http://localhost:5003/api/auth/login", formData, {withCredentials: true});
            const data = response.data.additional_claims;
            setUser(data);
            console.log(response.data.message);
            navigate("/");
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
            <h2>Welcome back 👋</h2>
            <p>Sign in to get started</p>
            <form onSubmit={handleSubmit}>
                <input type="email" name="email" placeholder="enter email" onChange={handleChange} value={formData.email} />
                <input type="password" name="password" placeholder="enter password" onChange={handleChange} value={formData.password} />
            </form>
            <p>Dont have an account? <a href="/register">Register</a></p>
        </div>
    )
}

export default Login



