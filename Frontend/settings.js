// Settings page: account details, workout reminders, and password

function setFieldError(field, message){
    const errMessage = field.parentElement.querySelector(".error-message");
    errMessage.innerText = message || "";
    field.classList.toggle("input-error", Boolean(message));
}

function showMessage(element, text, type){
    element.innerText = text;
    element.classList.toggle("success", type == "success");
    element.classList.toggle("error", type == "error");
}

class ProfileSettings{
    constructor(form){
        this.form = form;
        this.name = form.querySelector("#name");
        this.email = form.querySelector("#email");
        this.phone = form.querySelector("#phone");
        this.emailReminders = form.querySelector("#email-reminders");
        this.sms = form.querySelector("#sms-reminders");
        this.message = form.querySelector("#profile-message");
        this.button = form.querySelector(".save-button");

        // stays disabled until the current details load, so blanks never overwrite them
        this.button.disabled = true;

        this.form.addEventListener("submit", (e) => {
            e.preventDefault();
            if(this.validateFields()){
                this.save();
            }
        });

        this.load();
    }

    async load(){
        try{
            const response = await auth.apiFetch("/get-user-information");
            if(response.status == 401){
                return; // apiFetch is already sending the user to the login page
            }
            if(!response.ok){
                throw new Error("Failed to load user information: " + response.status);
            }

            this.fill(await response.json());
            showMessage(this.message, "", "");
            this.button.disabled = false;
        }catch(error){
            console.error("Error loading user information:", error);
            showMessage(this.message, "Could not load your account details. Please try again later.", "error");
        }
    }

    fill(user){
        this.name.value = user.name || "";
        this.email.value = user.email || "";
        this.phone.value = user.phone || "";
        this.emailReminders.checked = Boolean(user.email_reminders_enabled);
        this.sms.checked = Boolean(user.sms_reminders_enabled);
    }

    validateFields(){
        const email = this.email.value.trim();
        const phone = this.phone.value.trim();
        let valid = true;

        [this.email, this.phone].forEach((field) => setFieldError(field, ""));
        showMessage(this.message, "", "");

        if(email == "" && phone == ""){
            setFieldError(this.email, "Keep an email or a phone number on your account");
            setFieldError(this.phone, "Keep an email or a phone number on your account");
            valid = false;
        }

        if(email != "" && !/^\S+@\S+$/.test(email)){
            setFieldError(this.email, "Enter a valid email address");
            valid = false;
        }

        // same format the users table accepts: + then 7 to 15 digits, no leading 0
        if(phone != "" && !/^\+[1-9]\d{6,14}$/.test(phone)){
            setFieldError(this.phone, "Use the format +14085551234");
            valid = false;
        }

        if(this.emailReminders.checked && email == ""){
            setFieldError(this.email, "Add an email address to get email reminders");
            valid = false;
        }

        if(this.sms.checked && phone == ""){
            setFieldError(this.phone, "Add a phone number to get text reminders");
            valid = false;
        }

        return valid;
    }

    async save(){
        const body = {
            name: this.name.value.trim(),
            email: this.email.value.trim(),
            phone: this.phone.value.trim(),
            email_reminders_enabled: this.emailReminders.checked,
            sms_reminders_enabled: this.sms.checked
        };

        this.button.disabled = true; // prevents double submits while waiting
        showMessage(this.message, "Saving...", "");

        try{
            const response = await auth.apiFetch("/change-user-information", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body)
            });
            const data = await response.json().catch(() => ({}));

            if(response.ok){
                this.fill(data);
                showMessage(this.message, "Your changes have been saved.", "success");
            }else{
                showMessage(this.message, data.error || "Something went wrong, please try again", "error");
            }
        }catch(error){
            showMessage(this.message, "Could not reach the server", "error");
        }finally{
            this.button.disabled = false;
        }
    }
}

class PasswordSettings{
    constructor(form){
        this.form = form;
        this.current = form.querySelector("#current-password");
        this.newPassword = form.querySelector("#new-password");
        this.confirm = form.querySelector("#confirm-password");
        this.message = form.querySelector("#password-message");
        this.button = form.querySelector(".save-button");

        this.form.addEventListener("submit", (e) => {
            e.preventDefault();
            if(this.validateFields()){
                this.save();
            }
        });
    }

    validateFields(){
        let valid = true;

        [this.current, this.newPassword, this.confirm].forEach((field) => setFieldError(field, ""));
        showMessage(this.message, "", "");

        if(this.current.value == ""){
            setFieldError(this.current, "Enter your current password");
            valid = false;
        }

        if(this.newPassword.value == ""){
            setFieldError(this.newPassword, "New password cannot be blank");
            valid = false;
        }else if(this.newPassword.value == this.current.value){
            setFieldError(this.newPassword, "New password must be different from the current one");
            valid = false;
        }

        if(this.confirm.value != this.newPassword.value){
            setFieldError(this.confirm, "Passwords do not match");
            valid = false;
        }

        return valid;
    }

    async save(){
        this.button.disabled = true;
        showMessage(this.message, "Updating password...", "");

        try{
            const body = {
                current_password_hash: await hashPassword(this.current.value),
                new_password_hash: await hashPassword(this.newPassword.value)
            };
            const response = await auth.apiFetch("/change-password", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body)
            });
            const data = await response.json().catch(() => ({}));

            if(response.ok){
                this.form.reset();
                showMessage(this.message, "Your password has been updated.", "success");
            }else if(response.status == 403){
                setFieldError(this.current, data.error || "Current password is incorrect");
                showMessage(this.message, "", "");
            }else{
                showMessage(this.message, data.error || "Something went wrong, please try again", "error");
            }
        }catch(error){
            showMessage(this.message, "Could not reach the server", "error");
        }finally{
            this.button.disabled = false;
        }
    }
}

const profileForm = document.querySelector("#profile-form");
const passwordForm = document.querySelector("#password-form");

if(profileForm){
    new ProfileSettings(profileForm);
}

if(passwordForm){
    new PasswordSettings(passwordForm);
}
