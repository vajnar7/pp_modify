# pp_modify

To add an offtake point, select **New offtake point**, enter its details
(including name, point code, city gate code, and supplier code), and select
**Add**. The point is submitted to the AddOfftakePointsEis API and saved in
the local database after the API accepts it. If the API request or database
save fails, check whether the point was added before retrying.
