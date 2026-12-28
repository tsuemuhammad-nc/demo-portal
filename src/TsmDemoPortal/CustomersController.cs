using System.Data.Common;
using Microsoft.AspNetCore.Mvc;

namespace TsmDemoPortal;

// PRACTICE ONLY: this has a deliberate security flaw for CodeQL to find. Never merge it.
[ApiController]
[Route("api/customers")]
public class CustomersController(DbConnection db) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> Find(string name)
    {
        await db.OpenAsync();
        await using var command = db.CreateCommand();
        command.CommandText = "SELECT Email FROM Customers WHERE Name = '" + name + "'";
        return Ok(await command.ExecuteScalarAsync());
    }
}
