workspace "TrailGear" "Online hiking equipment rental and booking management system." {

    model {
        customer = person "Customer" "Browses hiking gear, reserves equipment online, and tracks active or past rentals."
        shopAssistant = person "Shop Assistant" "Issues reserved gear to customers, inspects returned equipment, and settles deposits or late fees."

        trailGear = softwareSystem "TrailGear" "Manages hiking equipment inventory, online reservations, deposit holds, and rental lifecycle tracking." {
            webApp = container "Web App" "Displays the equipment catalog, handles booking forms, redirects to deposit payment, and provides staff return views." "HTML, CSS, JavaScript" "Browser"
            api = container "API" "Enforces booking rules (3-rental limit, stock availability, 30-minute hold expiration) and processes payment webhooks." "Python (FastAPI)"
            database = container "Database" "Stores customers, shop assistants, equipment inventory, rentals, rental items, and confirmed deposit payments." "PostgreSQL" "Database"
        }

        paymentProvider = softwareSystem "Payment Provider" "Processes online security deposit payments, sends webhook confirmations, and executes refunds." "External"

        # Person to container relationships
        customer -> webApp "Browses gear, submits bookings, and views rental status using"
        customer -> paymentProvider "Enters payment details to pay security deposits on"
        shopAssistant -> webApp "Issues reserved equipment and records gear returns using"

        # Container to container and external system relationships
        webApp -> api "Sends booking, status, and return requests to" "JSON/HTTPS"
        api -> database "Reads availability and writes rentals, items, and payments in" "SQL"
        api -> paymentProvider "Creates deposit payment sessions and requests refunds via" "JSON/HTTPS"
        paymentProvider -> api "Delivers asynchronous payment outcome notifications to" "Webhook / HTTPS"
    }

    views {
        systemContext trailGear "context" {
            include *
            autolayout tb
        }
        container trailGear "containers" {
            include *
            autolayout tb
        }
        styles {
            element "Person" {
                shape Person
                background #08427b
                color #ffffff
            }
            element "Software System" {
                background #1168bd
                color #ffffff
            }
            element "External" {
                background #8a8a8a
                color #ffffff
            }
            element "Container" {
                background #438dd5
                color #ffffff
            }
            element "Database" {
                shape Cylinder
            }
            element "Browser" {
                shape WebBrowser
            }
        }
    }
}
