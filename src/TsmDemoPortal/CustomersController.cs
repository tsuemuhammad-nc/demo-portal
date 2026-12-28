using System.Data.Common;
using Microsoft.AspNetCore.Mvc;

namespace TsmDemoPortal;

// PRACTICE ONLY: this had a deliberate SQL injection for CodeQL to find. There's no database behind it, so never merge it.
[ApiController]
[Route("api/customers")]
public class CustomersController(DbConnection db) : ControllerBase
{
    [HttpGet]
    public async Task<IActionResult> Find(string name)
    {
        await db.OpenAsync();
        await using var command = db.CreateCommand();
        command.CommandText = "SELECT Email FROM Customers WHERE Name = @name";
        var parameter = command.CreateParameter();
        parameter.ParameterName = "@name";
        parameter.Value = name;                                    // sent as data, so it can't change the SQL
        command.Parameters.Add(parameter);
        return Ok(await command.ExecuteScalarAsync());
    }
}
